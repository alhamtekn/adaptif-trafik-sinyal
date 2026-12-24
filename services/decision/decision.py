"""Karar servisi: eşik tabanlı adaptif sinyal kontrolü.

TOPIC_METRICS'ten pencere göstergelerini okur, her (run_id, kavşak) için durum tutar:
  - yoğunluk düzeyi (low/medium/high), histerezisli eşiklerle
  - yüksek düzeyin ardışık pencere sayısı
  - son plan değişikliğinin simülasyon zamanı (minimum kontrol aralığı için)
Gerekirse TOPIC_COMMANDS'a plan değişikliği yazar ve kararı ClickHouse'a kaydeder.
fixed modda komut göndermez.
"""
import json
import os
import time
from dataclasses import dataclass, field
from datetime import datetime

import yaml

# clickhouse_connect ve confluent_kafka yalnız main()/connect_ch() içinde import edilir.
# Böylece bu modül (saf yardımcılar ve TlsState) bu ağır istemciler kurulu olmadan da
# içe aktarılabilir; test_decision.py sıfırlama mantığını bu sayede koşturabilir.

E = os.environ
with open(E.get("CONFIG_PATH", "/config/config.yaml"), encoding="utf-8") as f:
    CFG = yaml.safe_load(f)
CTRL = CFG["control"]
TH = CTRL["thresholds"]
DIRECTION_SWITCH = CTRL.get("direction_switch")
PROG = CFG["programs"]


@dataclass
class TlsState:
    level: str = "low"
    high_streak: int = 0
    opposite_streak: int = 0
    last_evaluated_end: int = 0        # değerlendirilen son pencerenin bitişi (ms)
    data_time: int = 0                 # bu kavşaktan görülen en yeni ölçüm zamanı (ms)
    last_sim_time: float = -1e9        # bu kavşaktan görülen en büyük simülasyon zamanı (sn)
    last_switch_sim: float = -1e9
    program: str = PROG["normal"]
    pending: dict = field(default_factory=dict)   # bitiş(ms) -> pencerenin en güncel hali


def to_ms(ts: str) -> int:
    """Spark'ın to_json çıktısındaki zaman damgası ('2026-12-14T08:44:24.000Z') -> epoch ms."""
    return int(datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp() * 1000)

def level_of(q: float, prev: str) -> str:
    """Histerezis: üst düzeye çıkmak için *_enter, düzeyde kalmak için daha düşük *_exit eşiği."""
    if q >= TH["high_enter"] or (prev == "high" and q >= TH["high_exit"]):
        return "high"
    if q >= TH["medium_enter"] or (prev in ("high", "medium") and q >= TH["medium_exit"]):
        return "medium"
    return "low"


def target_program(st: TlsState, m: dict) -> str:
    if st.level in CTRL["plan_for_level"]:   # "high" tanımsızsa aşağıdaki yön kuralı çalışır
        st.opposite_streak = 0
        plan = CTRL["plan_for_level"][st.level]
        return st.program if plan == "keep" else plan

    gap = m["avg_queue_main"] - m["avg_queue_side"]
    candidate = PROG["main_priority"] if gap >= 0 else PROG["side_priority"]
    if not DIRECTION_SWITCH or st.program == PROG["normal"] or candidate == st.program:
        st.opposite_streak = 0
        return candidate

    if abs(gap) < DIRECTION_SWITCH["min_queue_gap"]:
        st.opposite_streak = 0
        return st.program

    st.opposite_streak += 1
    if st.opposite_streak < DIRECTION_SWITCH["consecutive_windows"]:
        return st.program
    return candidate

def now_ms() -> int:
    return int(time.time() * 1000)


# Bir koşu aynı RUN_ID ile yeniden başlatılırsa simülasyon zamanı ~0'a döner. Bellekteki eski
# last_switch_sim büyük kaldığı için interval kontrolü uzun süre komut göndermeyi engeller
# (handoff'taki bilinen tuzak). Bu eşik, bir koşunun uzunluğundan (≈1800+ sn) çok küçük,
# pencere yeniden sıralamasından (en çok birkaç pencere) çok büyük seçilir.
RUN_RESTART_GAP_S = 600.0


def is_rerun(prev_sim: float, sim_time: float) -> bool:
    """Gelen sim_time, bu kavşaktan görülen en büyük sim_time'dan belirgin ölçüde geriye
    düştüyse aynı RUN_ID yeniden koşuluyor demektir."""
    return prev_sim - sim_time > RUN_RESTART_GAP_S


def get_state(states: dict, key: tuple, sim_time: float) -> "TlsState":
    """key için durumu getirir; koşu yeniden başladıysa (sim_time geriye gitti) sıfırlar.
    Her çağrıda o kavşaktan görülen en büyük sim_time'ı günceller."""
    st = states.get(key)
    if st is not None and is_rerun(st.last_sim_time, sim_time):
        print(f"{key[0]} {key[1]}: koşu yeniden başladı "
              f"(sim {st.last_sim_time:.0f} -> {sim_time:.0f}), durum sıfırlandı", flush=True)
        st = None
    if st is None:
        st = states[key] = TlsState()
    st.last_sim_time = max(st.last_sim_time, sim_time)
    return st


def connect_ch():
    import clickhouse_connect
    for attempt in range(30):
        try:
            return clickhouse_connect.get_client(
                host=E["CLICKHOUSE_HOST"], port=int(E["CLICKHOUSE_PORT"]),
                username=E["CLICKHOUSE_USER"], password=E["CLICKHOUSE_PASSWORD"],
                database=E["CLICKHOUSE_DB"])
        except Exception as exc:  # noqa: BLE001
            print(f"ClickHouse bekleniyor ({attempt}): {exc}", flush=True)
            time.sleep(2)
    raise SystemExit("ClickHouse'a bağlanılamadı")


def main() -> None:
    from confluent_kafka import Consumer, Producer
    ch = connect_ch()
    producer = Producer({"bootstrap.servers": E["KAFKA_BOOTSTRAP"]})
    consumer = Consumer({"bootstrap.servers": E["KAFKA_BOOTSTRAP"], "group.id": "decision-service",
                         "auto.offset.reset": "latest"})
    consumer.subscribe([E["TOPIC_METRICS"]])
    states: dict[tuple[str, str], TlsState] = {}
    n_msgs, last_report = 0, time.time()
    print(f"karar servisi hazır. eşikler={TH} ardışık={CTRL['n_consecutive']} "
          f"min_aralık={CTRL['min_control_interval_s']}s", flush=True)

    while True:
        msg = consumer.poll(1.0)
        if msg is None:
            continue
        if msg.error():
            print(f"kafka hata: {msg.error()}", flush=True)
            continue
        m = json.loads(msg.value())
        n_msgs += 1
        if time.time() - last_report > 30:
            levels = {k[1]: (v.level, v.program) for k, v in states.items() if k[0] == m["run_id"]}
            print(f"[{m['run_id']}] {n_msgs} gösterge mesajı alındı, durum={levels}", flush=True)
            last_report = time.time()
        key = (m["run_id"], m["tls_id"])
        st = get_state(states, key, float(m["sim_time"]))

        # Spark 'update' modu, henüz kapanmamış pencereleri de (eksik veriyle) gönderir.
        # Kayan pencerede yeni bir pencerenin başlaması öncekinin bittiği anlamına GELMEZ.
        # Bir pencere ancak bu kavşaktan gelen veri zamanı pencerenin bitişini geçtiğinde
        # tamamlanmış sayılır; o ana kadar en güncel hali bekletilir.
        end_ms = to_ms(m["window_end"])
        if end_ms <= st.last_evaluated_end:
            continue                                   # değerlendirilmiş pencerenin geç güncellemesi
        st.pending[end_ms] = m
        st.data_time = max(st.data_time, int(m["last_produced_at"]))
        for done_end in sorted(e for e in st.pending if e <= st.data_time):
            done = st.pending.pop(done_end)
            st.last_evaluated_end = done_end
            evaluate(st, done, ch, producer)


def evaluate(st: TlsState, m: dict, ch, producer) -> None:
    """Tamamlanmış bir pencere için düzeyi günceller ve gerekirse plan değişikliği gönderir."""
    st.level = level_of(m["avg_queue"], st.level)
    st.high_streak = st.high_streak + 1 if st.level == "high" else 0

    if m["mode"] != "adaptive":
        return

    want = target_program(st, m)
    streak_ok = st.level != "high" or st.high_streak >= CTRL["n_consecutive"]
    interval_ok = m["sim_time"] - st.last_switch_sim >= CTRL["min_control_interval_s"]
    if want == st.program or not (streak_ok and interval_ok):
        return

    cmd = {"run_id": m["run_id"], "tls_id": m["tls_id"], "program": want, "reason": st.level,
           "decided_at": now_ms(), "source_produced_at": m["last_produced_at"],
           "sim_time": m["sim_time"], "avg_queue": m["avg_queue"]}
    producer.produce(E["TOPIC_COMMANDS"], key=m["tls_id"], value=json.dumps(cmd))
    producer.poll(0)
    ch.insert("decisions",
              [(cmd["run_id"], cmd["tls_id"], want, st.program, st.level, float(m["avg_queue"]),
                cmd["decided_at"], float(m["sim_time"]))],
              column_names=["run_id", "tls_id", "program", "prev_program", "reason", "avg_queue",
                            "decided_at", "sim_time"])
    print(f"{m['run_id']} {m['tls_id']}: {st.program} -> {want} "
          f"(düzey={st.level}, kuyruk={m['avg_queue']:.1f}, t={m['sim_time']:.0f})", flush=True)
    st.program, st.last_switch_sim = want, m["sim_time"]
    st.opposite_streak = 0

if __name__ == "__main__":
    main()
