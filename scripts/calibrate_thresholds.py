"""Eşik önerisi: normal senaryonun kuyruk dağılımından yoğunluk eşiklerini hesaplar.

Yöntem
  - Normal senaryoda (sabit zamanlı kontrol) her pencerenin ortalama kuyruğu (avg_queue) toplanır.
  - high_enter   = normal trafiğin p95'i  -> normal trafikte "yüksek" düzey nadiren tetiklenir
  - medium_enter = normal trafiğin p75'i
  - *_exit       = enter değerinin ~%70'i (histerezis bandı)
  - Yoğunluk senaryosu verilirse, yoğunluk döneminin medyanı high_enter ile karşılaştırılır:
    medyan high_enter'ın altındaysa eşik yoğunlukta da tetiklenmez -> uyarı.

Kullanım (sistem ayaktayken, proje klasöründe):
  docker compose run --rm --no-deps -v ./scripts:/scripts decision-service \
      python /scripts/calibrate_thresholds.py --normal normal_fixed_seed1 normal_fixed_seed2 \
      --surge surge_fixed_seed1 --surge-from 1200 --surge-to 2400

Çıktı config/config.yaml'a elle kopyalanacak bir 'thresholds' bloğudur. Script dosyaya yazmaz;
eşiği değiştirmek bilinçli bir karar olmalı.
"""
import argparse
import os
import sys

import clickhouse_connect


def connect():
    e = os.environ
    return clickhouse_connect.get_client(
        host=e.get("CLICKHOUSE_HOST", "clickhouse"), port=int(e.get("CLICKHOUSE_PORT", "8123")),
        username=e["CLICKHOUSE_USER"], password=e["CLICKHOUSE_PASSWORD"],
        database=e.get("CLICKHOUSE_DB", "traffic"))


def quantiles(ch, runs, t_from=None, t_to=None):
    """Kavşak başına ve tümü için kuyruk dağılımı. Simülasyonun ilk 300 sn'si (ısınma) atlanır."""
    where = "run_id IN {runs:Array(String)} AND sim_time >= 300"
    params = {"runs": runs}
    if t_from is not None:
        where += " AND sim_time BETWEEN {a:Float64} AND {b:Float64}"
        params.update(a=float(t_from), b=float(t_to))
    cols = """count(), quantile(0.50)(avg_queue), quantile(0.75)(avg_queue),
              quantile(0.90)(avg_queue), quantile(0.95)(avg_queue), max(avg_queue)"""
    per_tls = ch.query(f"SELECT tls_id, {cols} FROM traffic.tls_metrics FINAL WHERE {where} "
                       "GROUP BY tls_id ORDER BY tls_id", parameters=params).result_rows
    total = ch.query(f"SELECT 'TÜMÜ', {cols} FROM traffic.tls_metrics FINAL WHERE {where}",
                     parameters=params).result_rows
    return [tuple(r) for r in per_tls] + [tuple(r) for r in total]


def show(title, rows):
    print(f"\n{title}")
    print(f"{'kavşak':<8}{'pencere':>8}{'p50':>8}{'p75':>8}{'p90':>8}{'p95':>8}{'maks':>8}")
    for tls, n, p50, p75, p90, p95, mx in rows:
        print(f"{tls:<8}{n:>8}{p50:>8.1f}{p75:>8.1f}{p90:>8.1f}{p95:>8.1f}{mx:>8.1f}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--normal", nargs="+", required=True, help="normal senaryo run_id'leri (fixed mod)")
    ap.add_argument("--surge", nargs="*", default=[], help="yoğunluk senaryosu run_id'leri (fixed mod)")
    ap.add_argument("--surge-from", type=float, default=1200)
    ap.add_argument("--surge-to", type=float, default=2400)
    a = ap.parse_args()

    ch = connect()
    known = {r[0] for r in ch.query("SELECT DISTINCT run_id FROM traffic.tls_metrics").result_rows}
    missing = [r for r in a.normal + a.surge if r not in known]
    if missing:
        print(f"HATA: ClickHouse'ta bulunamayan koşular: {missing}", file=sys.stderr)
        print(f"Mevcut koşular: {sorted(known)}", file=sys.stderr)
        return 1

    normal = quantiles(ch, a.normal)
    show(f"Normal senaryo ({', '.join(a.normal)})", normal)
    tot = normal[-1]
    p75, p95 = tot[3], tot[5]

    high_enter = max(1, round(p95))
    high_exit = max(1, round(high_enter * 0.7))
    medium_enter = max(1, round(p75))
    if medium_enter >= high_enter:
        medium_enter = max(1, high_enter - 2)
    medium_exit = max(0, min(round(medium_enter * 0.7), medium_enter - 1))

    ok = True
    if a.surge:
        surge = quantiles(ch, a.surge, a.surge_from, a.surge_to)
        show(f"Yoğunluk dönemi {a.surge_from:.0f}-{a.surge_to:.0f} sn ({', '.join(a.surge)})", surge)
        surge_p50 = surge[-1][2]
        if surge_p50 < high_enter:
            ok = False
            print(f"\nUYARI: Yoğunluk dönemindeki medyan kuyruk ({surge_p50:.1f}) önerilen high_enter "
                  f"({high_enter}) değerinin altında. Bu eşikle adaptif kontrol yoğunlukta da nadiren "
                  "tetiklenir. Ya yoğunluk senaryosu yeterince yoğun değil ya da tek bir eşik tüm "
                  "kavşaklara uymuyor (kavşak satırlarına bakın).")

    print("\nÖnerilen eşikler (config/config.yaml -> control.thresholds):\n")
    print("  thresholds:")
    print(f"    medium_enter: {medium_enter}")
    print(f"    medium_exit: {medium_exit}")
    print(f"    high_enter: {high_enter}")
    print(f"    high_exit: {high_exit}")
    print(f"\nGerekçe: high_enter = normal p95 ({p95:.1f}), medium_enter = normal p75 ({p75:.1f}), "
          "çıkış eşikleri giriş değerinin ~%70'i.")
    return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main())
