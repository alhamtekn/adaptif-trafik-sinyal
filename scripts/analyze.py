"""SUMO çıktılarından sabit zamanlı / adaptif karşılaştırma tablosu üretir.

Kullanım:  python scripts/analyze.py   (gereken: pip install sumolib pandas matplotlib)
Çıktılar:  results/summary_runs.csv, results/comparison.csv, results/fig_*.png

Trafik metrikleri SUMO'nun kendi çıktılarından hesaplanır (Spark'tan değil):
  - tripinfo: seyahat süresi, bekleme, zaman kaybı, duruş sayısı, hız
  - summary : her adımda ağda duran araç sayısı (halting)       -> queue_veh_mean, queue_veh_max
  - queue   : her adımda şerit başına kuyruk uzunluğu, metre     -> queue_len_m_mean, queue_len_m_max
"""
import glob
import json
import os
import xml.etree.ElementTree as ET

import pandas as pd
from sumolib.xml import parse

RES = os.path.join(os.path.dirname(__file__), "..", "results")
COLS = ["duration", "waitingTime", "timeLoss", "waitingCount", "routeLength", "arrival"]
# Düşük olması iyi olan metrikler (iyileşme % = (fixed - adaptive) / fixed)
LOWER_BETTER = ["travel_time", "waiting_time", "time_loss", "stops", "unfinished",
                "queue_veh_mean", "queue_veh_max", "queue_len_m_mean", "queue_len_m_max"]


def queue_metrics(prefix: str) -> dict:
    """Kuyruk uzunluğu, araç ve metre cinsinden.

    summary.xml: <step time=".." halting=".."/>  ağda hızı 0,1 m/s altındaki araç sayısı.
    queue.xml  : <data timestep=".."><lanes><lane queueing_length=".."/>  kuyruğu olan her şerit.
    Kuyruğu olmayan adımlarda queue.xml'de şerit yoktur; o adımlar ortalamaya 0 olarak girer.
    Dosyalar büyük olabildiği için iterparse ile satır satır okunur.
    """
    halting = [float(e.get("halting")) for _, e in ET.iterparse(prefix + "_summary.xml")
               if e.tag == "step"]
    totals, lane_max = [], 0.0
    for _, e in ET.iterparse(prefix + "_queue.xml"):
        if e.tag == "data":
            lens = [float(l.get("queueing_length")) for l in e.iter("lane")]
            totals.append(sum(lens))
            lane_max = max([lane_max, *lens])
            e.clear()
    return {
        "queue_veh_mean": sum(halting) / len(halting) if halting else float("nan"),
        "queue_veh_max": max(halting) if halting else float("nan"),
        "queue_len_m_mean": sum(totals) / len(totals) if totals else float("nan"),
        "queue_len_m_max": lane_max if totals else float("nan"),
    }


def run_metrics(prefix: str) -> dict:
    meta = json.load(open(prefix + "_meta.json", encoding="utf-8"))
    # parse_fast özniteliklerin dosyadaki sırasına bağlıdır ve sessizce boş döner; parse sıradan bağımsız
    t = pd.DataFrame([[getattr(e, c) for c in COLS] for e in parse(prefix + "_tripinfo.xml", "tripinfo")],
                     columns=COLS).astype(float)
    # --tripinfo-output.write-unfinished ile koşu bitince hâlâ yolda olan araçlar da yazılır; onların
    # arrival değeri negatiftir (varmadılar). Bunları ayrı sayarız: throughput yalnız tamamlanan araçları
    # içerir, ama gecikme/bekleme ortalamalarına dahil kalırlar ki en sıkışan araçlar tablodan kaybolmasın.
    finished = int((t.arrival >= 0).sum())
    unfinished = int((t.arrival < 0).sum())
    return {
        "run_id": meta["run_id"], "scenario": meta["scenario"], "mode": meta["mode"], "seed": meta["seed"],
        "trips": finished,
        "unfinished": unfinished,
        "throughput_veh_h": finished / meta["sim_end"] * 3600,
        "travel_time": t.duration.mean(),
        "waiting_time": t.waitingTime.mean(),
        "time_loss": t.timeLoss.mean(),
        "stops": t.waitingCount.mean(),
        "avg_speed": (t.routeLength / t.duration).mean(),
        **queue_metrics(prefix),
    }


def main() -> None:
    prefixes = [p[: -len("_meta.json")] for p in glob.glob(os.path.join(RES, "*_meta.json"))]
    prefixes = [p for p in prefixes
                if all(os.path.exists(p + s) for s in ("_tripinfo.xml", "_summary.xml", "_queue.xml"))]
    if not prefixes:
        print("results/ içinde tamamlanmış koşu yok")
        return
    runs = pd.DataFrame([run_metrics(p) for p in prefixes]).sort_values(["scenario", "mode", "seed"])
    if (runs.trips == 0).any():
        print("UYARI: araç tamamlamamış koşular var:", list(runs.run_id[runs.trips == 0]))
    runs.to_csv(os.path.join(RES, "summary_runs.csv"), index=False)

    metrics = ["throughput_veh_h", "unfinished", "travel_time", "waiting_time", "time_loss", "stops",
               "avg_speed", "queue_veh_mean", "queue_veh_max", "queue_len_m_mean", "queue_len_m_max"]
    agg = runs.groupby(["scenario", "mode"])[metrics].agg(["mean", "std"])
    print(agg.round(2).to_string())

    rows = []
    for scen in runs.scenario.unique():
        try:
            f = agg.loc[(scen, "fixed")]
            a = agg.loc[(scen, "adaptive")]
        except KeyError:
            continue
        for m in metrics:
            fv, av = f[(m, "mean")], a[(m, "mean")]
            if fv == 0:
                imp = float("nan")          # sabit koşuda taban 0 ise yüzde değişim tanımsız
            else:
                imp = (fv - av) / fv * 100 if m in LOWER_BETTER else (av - fv) / fv * 100
            rows.append({"scenario": scen, "metric": m, "fixed": fv, "adaptive": av, "improvement_pct": imp})
    comp = pd.DataFrame(rows, columns=["scenario", "metric", "fixed", "adaptive", "improvement_pct"])
    comp.to_csv(os.path.join(RES, "comparison.csv"), index=False)
    if comp.empty:
        print("\nKarşılaştırma yok: aynı senaryonun hem fixed hem adaptive koşusu gerekiyor.")
    else:
        print("\nİyileşme (%; pozitif = adaptif daha iyi)")
        print(comp.pivot(index="metric", columns="scenario", values="improvement_pct").round(1).to_string())

    try:
        import matplotlib.pyplot as plt
    except ImportError:
        return
    # Türkçe eksen adı + birim (grafikte İngilizce sütun adı yerine). Birim parantez içinde.
    LABELS = {
        "waiting_time": "Ortalama bekleme süresi (sn)",
        "travel_time": "Ortalama seyahat süresi (sn)",
        "time_loss": "Ortalama zaman kaybı (sn)",
        "stops": "Araç başına duruş sayısı",
        "queue_veh_mean": "Ortalama kuyruk (araç)",
        "queue_len_m_mean": "Ortalama kuyruk uzunluğu (m)",
    }
    MODE_TR = {"fixed": "sabit", "adaptive": "adaptif"}
    for m, label in LABELS.items():
        mean = agg[(m, "mean")].unstack("mode")
        std = agg[(m, "std")].unstack("mode")
        ax = mean.plot.bar(yerr=std, capsize=3, figsize=(7, 4), rot=0)
        ax.set_ylabel(label)                        # Türkçe ad + birim
        ax.set_xlabel("Senaryo")
        ax.set_title(f"{label.split(' (')[0]}: sabit vs adaptif (3 tohum ortalaması ± std)")
        ax.legend([MODE_TR.get(c, c) for c in mean.columns], title="Kontrol")
        plt.tight_layout()
        plt.savefig(os.path.join(RES, f"fig_{m}.png"), dpi=150)
        plt.close()


if __name__ == "__main__":
    main()
