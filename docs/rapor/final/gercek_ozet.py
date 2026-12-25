"""Araç uyarmalı kontrolün gerçek hat koşularını SUMO çıktılarından özetler.

Çalıştırma: python docs/rapor/final/gercek_ozet.py <results klasörü>
Çıktı: gercek-kosular.csv. Ölçüt tanımları scripts/analyze.py ile aynıdır: bekleme ve seyahat,
süre sonunda ağda kalan araçları da içerir; biten yalnız tamamlanan yolculuktur.
"""
import csv
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from statistics import mean

D = Path(__file__).resolve().parent
kaynak = Path(sys.argv[1])
SEN = ["normal", "surge", "side_surge", "lane_closure"]


def olc(on):
    t = [e.attrib for _, e in ET.iterparse(f"{on}_tripinfo.xml") if e.tag == "tripinfo"]
    adim, toplam, en_uzun = 0, 0.0, 0.0
    for _, e in ET.iterparse(f"{on}_queue.xml"):
        if e.tag == "data":
            b = [float(l.get("queueing_length")) for l in e.iter("lane")]
            adim, toplam, en_uzun = adim + 1, toplam + sum(b), max([en_uzun, *b])
            e.clear()
    son = [e.get("time") for _, e in ET.iterparse(f"{on}_summary.xml") if e.tag == "step"][-1]
    assert float(son) >= 3599, f"{on}: koşu yarım ({son})"
    o = lambda k: mean(float(x[k]) for x in t)
    biten = sum(float(x["arrival"]) >= 0 for x in t)
    return {"trips": biten, "unfinished": len(t) - biten, "throughput_veh_h": biten,
            "travel_time": o("duration"), "waiting_time": o("waitingTime"), "stops": o("waitingCount"),
            "avg_speed": mean(float(x["routeLength"]) / float(x["duration"]) for x in t if float(x["duration"])),
            "queue_len_m_mean": toplam / adim, "queue_len_m_max": en_uzun}


if __name__ == "__main__":
    satir = []
    for s in SEN:
        for t in (1, 2, 3):
            ad = "uyarmali_surge_adaptive_seed1" if (s, t) == ("surge", 1) else f"uygercek_{s}_adaptive_seed{t}"
            satir.append({"scenario": s, "seed": t, **{k: round(v, 4) for k, v in olc(kaynak / ad).items()}})
    with open(D / "gercek-kosular.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, satir[0], lineterminator="\n")
        w.writeheader()
        w.writerows(satir)
    print(f"{len(satir)} koşu yazıldı")
