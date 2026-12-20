"""Sistem (veri hattı) metrikleri: ClickHouse'tan uçtan uca gecikme, işleme hızı ve
veri sürekliliği. Trafik sonuçları değil, SİSTEMİN hızı ve kesintisizliği ölçülür.

Her koşu (run_id) için ayrı rapor verir; farklı koşular farklı zamanlarda yazıldığı için
hepsini birlikte toplamak süreyi anlamsız kılar.

Kullanım (altyapı ayaktayken, bilgisayarınızda ya da container'da):
    python scripts/system_metrics.py                 # tüm koşular
    python scripts/system_metrics.py --run surge_adaptive_seed1

Bağlantı .env'deki CLICKHOUSE_* değerlerinden gelir; yoksa localhost:8123 varsayılır.
Yalnız stdlib kullanır (clickhouse_connect gerektirmez): HTTP arayüzü (8123) üzerinden sorgular.
"""
import argparse
import base64
import os
import statistics
import urllib.request

HOST = os.environ.get("CLICKHOUSE_HOST", "localhost")
# Container içinde 'clickhouse', host'tan 'localhost'. Servis adı çözülemezse host'a düş.
if HOST == "clickhouse" and os.environ.get("SYSTEM_METRICS_LOCAL"):
    HOST = "localhost"
PORT = os.environ.get("CLICKHOUSE_HTTP_PORT", os.environ.get("CLICKHOUSE_PORT", "8123"))
USER = os.environ.get("CLICKHOUSE_USER", "traffic")
PASSWORD = os.environ.get("CLICKHOUSE_PASSWORD", "traffic")
DB = os.environ.get("CLICKHOUSE_DB", "traffic")
URL = f"http://{HOST}:{PORT}/"
AUTH = "Basic " + base64.b64encode(f"{USER}:{PASSWORD}".encode()).decode()


def ch(sql: str) -> list[list[str]]:
    """TSV döndüren bir sorgu çalıştırır, satırları alan listesine böler."""
    req = urllib.request.Request(URL, data=sql.encode("utf-8"),
                                 headers={"Authorization": AUTH})
    with urllib.request.urlopen(req, timeout=30) as resp:          # noqa: S310 (sabit yerel URL)
        text = resp.read().decode("utf-8")
    return [line.split("\t") for line in text.splitlines() if line]


def run_ids(flt: str | None) -> list[str]:
    if flt:
        return [flt]
    rows = ch(f"SELECT DISTINCT run_id FROM {DB}.control_applied ORDER BY run_id FORMAT TSV")
    return [r[0] for r in rows]


def latency(run: str) -> dict:
    """control_applied'dan uçtan uca gecikme. latency_ms = uygulama - kaynak ölçüm zamanı."""
    q = (f"SELECT count(), "
         f"quantile(0.5)(latency_ms), quantile(0.95)(latency_ms), "
         f"quantile(0.5)(decision_ms), quantile(0.95)(decision_ms) "
         f"FROM {DB}.control_applied WHERE run_id = '{run}' FORMAT TSV")
    r = ch(q)[0]
    return {"n_cmd": int(r[0]), "lat_p50": float(r[1]), "lat_p95": float(r[2]),
            "dec_p50": float(r[3]), "dec_p95": float(r[4])}


def throughput(run: str) -> dict:
    """İşleme hızı: Spark'ın yazdığı metrik satırı sayısı / bu satırların yazıldığı süre.
    Ham n_records toplamı yan bilgi olarak da döner (pencereler örtüştüğü için toplam gerçek
    ham kayıt sayısından büyüktür)."""
    q = (f"SELECT count(), "
         f"(toUnixTimestamp64Milli(max(inserted_at)) - toUnixTimestamp64Milli(min(inserted_at)))/1000.0, "
         f"sum(n_records), avg(n_records) "
         f"FROM {DB}.tls_metrics FINAL WHERE run_id = '{run}' FORMAT TSV")
    r = ch(q)[0]
    rows, span_s, raw_sum, raw_avg = int(r[0]), float(r[1]), int(r[2]), float(r[3])
    return {"rows": rows, "span_s": span_s,
            "rows_per_s": rows / span_s if span_s > 0 else float("nan"),
            "raw_sum": raw_sum, "raw_avg": raw_avg}


def continuity(run: str) -> list[dict]:
    """Veri sürekliliği: kavşak başına ardışık pencereler arasında boşluk sayısı.
    Beklenen kayma, farkların medyanıdır (kaymayı veriden okur); bunun 1.5 katını aşan
    her fark bir boşluk (eksik pencere) sayılır."""
    q = (f"SELECT tls_id, toUnixTimestamp64Milli(window_start) AS ws "
         f"FROM {DB}.tls_metrics FINAL WHERE run_id = '{run}' "
         f"ORDER BY tls_id, window_start FORMAT TSV")
    by_tls: dict[str, list[int]] = {}
    for tls, ws in ch(q):
        by_tls.setdefault(tls, []).append(int(ws))
    out = []
    for tls, starts in by_tls.items():
        diffs = [b - a for a, b in zip(starts, starts[1:])]
        if not diffs:
            out.append({"tls": tls, "windows": len(starts), "slide_ms": 0,
                        "gaps": 0, "max_gap_ms": 0})
            continue
        slide = statistics.median(diffs)
        thr = 1.5 * slide
        gaps = [d for d in diffs if d > thr]
        out.append({"tls": tls, "windows": len(starts), "slide_ms": int(slide),
                    "gaps": len(gaps), "max_gap_ms": max(diffs)})
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default=None, help="Yalnız bu run_id (varsayılan: tüm koşular)")
    a = ap.parse_args()

    runs = run_ids(a.run)
    if not runs:
        print("control_applied boş: önce bir adaptif koşu yapın.")
        return

    for run in runs:
        lat = latency(run)
        thr = throughput(run)
        print(f"\n=== {run} ===")
        print(f"  Uçtan uca gecikme (ms):  p50={lat['lat_p50']:.0f}  p95={lat['lat_p95']:.0f}  "
              f"(komut sayısı={lat['n_cmd']})")
        print(f"  Karar gecikmesi (ms):    p50={lat['dec_p50']:.0f}  p95={lat['dec_p95']:.0f}")
        print(f"  İşlenen kayıt/sn:        {thr['rows_per_s']:.2f} metrik satırı/sn "
              f"({thr['rows']} satır / {thr['span_s']:.0f} sn)")
        print(f"    (ham n_records toplamı={thr['raw_sum']}, pencere ort.={thr['raw_avg']:.1f})")
        print("  Veri sürekliliği (kavşak başına):")
        for c in continuity(run):
            print(f"    {c['tls']}: {c['windows']} pencere, kayma≈{c['slide_ms']} ms, "
                  f"boşluk={c['gaps']}, en büyük aralık={c['max_gap_ms']} ms")


if __name__ == "__main__":
    main()
