"""Final raporu üretir: tablolar ölçüm CSV'lerinden okunur, metin sablon.html'dedir.

Çalıştırma: python docs/rapor/final/uret.py
Çıktı: final-rapor.html (PDF bundan basılır, komut README.md'de)
"""
import base64
import csv
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from statistics import mean

D = Path(__file__).resolve().parent
R = D.parent
SEN = {"normal": "Normal", "surge": "Ana yol yoğunluğu",
       "side_surge": "Yan yol yoğunluğu", "lane_closure": "Şerit kapanması"}


def oku(yol):
    with open(R / yol, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def s(v, n=2):
    return f"{float(v):,.{n}f}".replace(",", " ").replace(".", ",").replace(" ", ".")


def yuzde(a, b):
    p = (b - a) / a * 100
    deger = s(abs(p), 1)
    isaret = "" if deger == "0,0" else "+" if p > 0 else "−"
    return isaret + "%" + deger


def tablo(baslik, satirlar):
    h = "".join(f"<th>{x}</th>" for x in baslik)
    g = "".join("<tr>" + "".join(f"<td>{x}</td>" for x in r) + "</tr>" for r in satirlar)
    return f"<table><thead><tr>{h}</tr></thead><tbody>{g}</tbody></table>"


def resim(yol):
    p = R / yol
    tur = "svg+xml" if p.suffix == ".svg" else "png"
    return f'<img src="data:image/{tur};base64,{base64.b64encode(p.read_bytes()).decode()}">'


# --- Ana deney: 24 koşu ---
KAR = {(r["scenario"], r["metric"]): (float(r["fixed"]), float(r["adaptive"]))
       for r in oku("22-aralik/comparison.csv")}


def karsilastirma(metrikler, KAR=KAR, ad2="Adaptif"):
    govde = ""
    for k, ad in SEN.items():
        satir = []
        for m, etiket, n in metrikler:
            a, b = KAR[k, m]
            satir.append((ad if m == metrikler[0][0] else "", etiket, s(a, n), s(b, n), yuzde(a, b)))
        # her senaryo ayrı tbody: sayfa sonunda ortadan bölünmesin
        govde += re.search("<tbody>.*</tbody>", tablo([], satir))[0]
    return re.sub("<tbody></tbody>", lambda _: govde, tablo(["Senaryo", "Ölçüt", "Sabit", ad2, "Değişim"], []))


OLCUTLER = [
    ("waiting_time", "Bekleme (sn)", 2), ("travel_time", "Seyahat süresi (sn)", 2),
    ("throughput_veh_h", "Akış (araç/sa)", 0), ("avg_speed", "Ortalama hız (m/sn)", 2),
    ("stops", "Araç başına duruş", 2), ("queue_len_m_mean", "Ağdaki toplam kuyruk, ort. (m)", 1),
    ("queue_len_m_max", "En uzun şerit kuyruğu (m)", 1),
    ("unfinished", "Süre sonunda ağda kalan", 1)]
ana = karsilastirma(OLCUTLER)

# --- Politika sürümleri, ana yol yoğunluğu ---
YON = oku("yon-histerezisi/yon-histerezisi-sonuclari.csv")
GERCEK = oku("final/gercek-kosular.csv")
assert len(GERCEK) == 12
KAR2 = {(k, m): (KAR[k, m][0], mean(float(r[m]) for r in GERCEK if r["scenario"] == k))
        for k in SEN for m, _, _ in OLCUTLER}
uyarmali = karsilastirma([o for o in OLCUTLER if o[0] != "queue_len_m_max"], KAR2, "Araç uyarmalı")


def grafik():
    """Üç kontrolün senaryo bazında ortalama beklemesi."""
    renk = [("Sabit", "#1f4e79"), ("İlk adaptif", "#a9b7c3"), ("Araç uyarmalı", "#0b7a5b")]
    p, enb = [], 247.2
    for i, (k, ad) in enumerate(SEN.items()):
        x0 = 30 + i * 180
        for j, v in enumerate((*KAR[k, "waiting_time"], KAR2[k, "waiting_time"][1])):
            h, x = v / enb * 190, x0 + j * 48
            p.append(f'<rect x="{x}" y="{230 - h:.1f}" width="42" height="{h:.1f}" fill="{renk[j][1]}"/>'
                     f'<text x="{x + 21}" y="{224 - h:.1f}" text-anchor="middle" font-size="13">{s(v, 1)}</text>')
        p.append(f'<text x="{x0 + 69}" y="250" text-anchor="middle" font-size="14">{ad}</text>')
    for j, (ad, r) in enumerate(renk):
        p.append(f'<rect x="{30 + j * 130}" y="268" width="13" height="13" fill="{r}"/>'
                 f'<text x="{49 + j * 130}" y="279" font-size="13">{ad}</text>')
    return f'<svg viewBox="0 0 740 290"><line x1="20" y1="230" x2="730" y2="230" stroke="#c9cfd6"/>{"".join(p)}</svg>'



def surum(ad, on):
    w = [float(r[f"{on}_waiting_time"]) for r in YON]
    return (ad, s(w[0]), s(w[1]), s(w[2]), s(mean(w)), s(sum(float(r[f"{on}_trips"]) for r in YON), 0))


u = [r for r in GERCEK if r["scenario"] == "surge"]
surumler = tablo(
    ["Kontrol", "Tohum 1", "Tohum 2", "Tohum 3", "Ortalama", "Biten (toplam)"],
    [surum("Sabit", "fixed"), surum("İlk adaptif (ana deney)", "old"), surum("+ güvenli faz geçişi", "safe"),
     surum("+ yön histerezisi", "direction"),
     ("Araç uyarmalı", *(s(r["waiting_time"]) for r in u), s(mean(float(r["waiting_time"]) for r in u)),
      s(sum(int(r["trips"]) for r in u), 0))])

# --- Benzetim: ayarda kullanılmayan tohumlar 4-13 ---
BEN = [r for r in oku("arac-uyarmali/benzetim-sonuclari.csv") if int(r["tohum"]) >= 4]
ben = []
for k, ad in SEN.items():
    r = [x for x in BEN if x["senaryo"] == k]
    a, b = (mean(float(x[c]) for x in r) for c in ("sabit_bekleme", "yeni_bekleme"))
    az = sum(float(x["yeni_bekleme"]) < float(x["sabit_bekleme"]) for x in r)
    ba, bb = (sum(int(x[c]) for x in r) for c in ("sabit_biten", "yeni_biten"))
    ben.append((ad, s(a, 1), s(b, 1), yuzde(a, b), f"{az}/{len(r)}", f"{s(ba, 0)} → {s(bb, 0)}"))
benzetim = tablo(["Senaryo", "Sabit (sn)", "Araç uyarmalı (sn)", "Değişim",
                  "Azalan tohum", "Biten yolculuk"], ben)

ek = tablo(["Senaryo", "Mod", "Tohum", "Biten", "Ağda kalan", "Seyahat (sn)", "Bekleme (sn)", "Duruş", "Hız (m/sn)"], [
    (SEN[r["scenario"]], "Sabit" if r["mode"] == "fixed" else "Adaptif", r["seed"], r["trips"], s(r["unfinished"], 0),
     s(r["travel_time"]), s(r["waiting_time"]), s(r["stops"]), s(r["avg_speed"]))
    for k in SEN for r in sorted(oku("22-aralik/summary_runs.csv"), key=lambda r: (r["mode"] != "fixed", int(r["seed"])))
    if r["scenario"] == k])


SABIT = {(r["scenario"], r["seed"]): r for r in oku("22-aralik/summary_runs.csv") if r["mode"] == "fixed"}
ek2 = tablo(["Senaryo", "Tohum", "Sabit bekleme (sn)", "Araç uyarmalı (sn)", "Değişim", "Biten, sabit → yeni", "Ağda kalan, sabit → yeni"], [
    (SEN[r["scenario"]], r["seed"], s(b["waiting_time"]), s(r["waiting_time"]),
     yuzde(float(b["waiting_time"]), float(r["waiting_time"])), f'{b["trips"]} → {r["trips"]}',
     f'{s(b["unfinished"], 0)} → {r["unfinished"]}')
    for r in GERCEK for b in [SABIT[r["scenario"], r["seed"]]]])


# --- Koridor haritası, doğrudan SUMO ağından ---
def harita():
    kok = ET.parse(R.parents[1] / "sumo/net/corridor.net.xml").getroot()
    kav = {}
    for j in kok.iter("junction"):
        for ad, on in (("K1", "cluster_2043023758"), ("K2", "cluster_1823532836"), ("K3", "6518098789")):
            if j.get("id").startswith(on) and j.get("type") == "traffic_light":
                kav[ad] = (float(j.get("x")), float(j.get("y")))
    assert len(kav) == 3, kav
    x0, x1 = kav["K1"][0] - 170, kav["K3"][0] + 170
    yo = mean(y for _, y in kav.values())
    y0, y1 = yo - 170, yo + 170
    cizgi = []
    for e in kok.iter("edge"):
        if e.get("function") == "internal":
            continue
        gmk = "Gazi Mustafa Kemal" in (e.get("name") or "")
        for l in e.iter("lane"):
            p = [tuple(map(float, q.split(",")[:2])) for q in l.get("shape").split()]
            if any(x0 <= x <= x1 and y0 <= y <= y1 for x, y in p):
                d = " ".join(f"{x - x0:.1f},{y1 - y:.1f}" for x, y in p)
                cizgi.append((gmk, f'<polyline points="{d}" fill="none" stroke="{"#1f4e79" if gmk else "#b8bec6"}" stroke-width="{4 if gmk else 2.5}"/>'))
    cizgi = "".join(c for _, c in sorted(cizgi, key=lambda t: t[0]))
    nokta = "".join(
        f'<circle cx="{x - x0:.1f}" cy="{y1 - y:.1f}" r="13" fill="#c0492b"/>'
        f'<text x="{x - x0:.1f}" y="{y1 - y - 24:.1f}" font-size="30" font-weight="700" text-anchor="middle" '
        f'stroke="#fff" stroke-width="7" paint-order="stroke">{ad}</text>' for ad, (x, y) in kav.items())
    return (f'<svg class="harita" viewBox="0 0 {x1 - x0:.0f} {y1 - y0:.0f}">{cizgi}{nokta}'
            f'<g stroke="#222" stroke-width="3"><line x1="30" y1="{y1 - y0 - 22:.0f}" x2="230" y2="{y1 - y0 - 22:.0f}"/></g>'
            f'<text x="130" y="{y1 - y0 - 32:.0f}" font-size="22" text-anchor="middle">200 m</text></svg>')


yer = {"ANA": ana, "SURUMLER": surumler, "BENZETIM": benzetim, "EK": ek, "HARITA": harita(),
       "MIMARI": resim("mimari-veri-akisi.svg"), "F_BEKLEME": resim("22-aralik/fig_waiting_time.png"),
       "F_KUYRUK": resim("22-aralik/fig_queue_len_m_mean.png"),
       "UYARMALI": uyarmali, "EK2": ek2, "F_GERCEK": grafik(),
       "F_TOHUM": resim("arac-uyarmali/uyarmali-tohum-surge.svg")}
html = (D / "sablon.html").read_text(encoding="utf-8")
html = re.sub(r"\{\{(\w+)\}\}", lambda m: yer[m[1]], html)
(D / "final-rapor.html").write_text(html, encoding="utf-8")
print("yazıldı: final-rapor.html")
