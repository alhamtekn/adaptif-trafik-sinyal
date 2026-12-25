"""Bütün deney sonuçlarını tek HTML sayfasında tablolar.

Çalıştırma: python docs/rapor/final/sonuclar.py <results klasörü>
Biten gerçek koşular klasörden ölçülür; bitmeyenler "bitmedi" görünür. Çıktı: sonuclar.html
"""
import csv
import sys
from datetime import datetime
from pathlib import Path
from statistics import mean

from gercek_ozet import olc

D = Path(__file__).resolve().parent
KAYNAK = Path(sys.argv[1])
SEN = {"normal": "Normal", "surge": "Ana yol yoğunluğu", "side_surge": "Yan yol yoğunluğu",
       "lane_closure": "Şerit kapanması"}


def oku(yol):
    with open(D.parent / yol, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def s(v, n=2):
    return f"{float(v):,.{n}f}".replace(",", " ").replace(".", ",").replace(" ", ".")


def fark(a, b, artis_iyi=False):
    p = (b - a) / a * 100
    d = s(abs(p), 1)
    if d == "0,0":
        return '<span>%0,0</span>'
    iyi = (p > 0) == artis_iyi
    return f'<span class="{"iyi" if iyi else "kotu"}">{"+" if p > 0 else "−"}%{d}</span>'


def tablo(baslik, satirlar, sinif=""):
    h = "".join(f'<th scope="col">{x}</th>' for x in baslik)
    g = "".join(f'<tr{" class=ort" if r[0] == "*" else ""}>' + "".join(
        f'<td>{x}</td>' for x in (r[1:] if r[0] == "*" else r)) + "</tr>" for r in satirlar)
    return f'<div class="kay"><table class="{sinif}"><thead><tr>{h}</tr></thead><tbody>{g}</tbody></table></div>'


sabit = {(r["scenario"], int(r["seed"])): r for r in oku("22-aralik/summary_runs.csv") if r["mode"] == "fixed"}


def gercek(k, t):
    ad = f"uyk75_{k}_adaptive_seed{t}"
    log = KAYNAK / f"{ad}.log"
    if log.exists() and "bitti." in log.read_text(encoding="utf-8", errors="ignore"):
        return olc(KAYNAK / ad)


satir, biten, iyi, tam = [], 0, 0, []
for k, ad in SEN.items():
    ciftler = []
    for t in (1, 2, 3):
        a, b = sabit[k, t], gercek(k, t)
        if not b:
            satir.append((ad, t, s(a["waiting_time"]), '<i>bitmedi</i>', "", s(a["trips"], 0), "", s(a["unfinished"], 0), ""))
            continue
        w = float(a["waiting_time"])
        biten += 1
        iyi += b["waiting_time"] < w
        ciftler.append((w, b["waiting_time"], int(a["trips"]), b["trips"], float(a["unfinished"]), b["unfinished"]))
        satir.append((ad, t, s(w), s(b["waiting_time"]), fark(w, b["waiting_time"]), s(a["trips"], 0),
                      s(b["trips"], 0), s(a["unfinished"], 0), s(b["unfinished"], 0)))
    if len(ciftler) == 3:
        m = [mean(c[i] for c in ciftler) for i in range(6)]
        tam.append((ad, m[0], m[1]))
        satir.append(("*", ad, "ortalama", s(m[0]), s(m[1]), fark(m[0], m[1]), s(m[2], 0), s(m[3], 0), s(m[4], 0), s(m[5], 0)))
t_gercek = tablo(["Senaryo", "Tohum", "Sabit bekleme (sn)", "Araç uyarmalı (sn)", "Değişim", "Biten, sabit",
                  "Biten, uyarmalı", "Ağda kalan, sabit", "Ağda kalan, uyarmalı"], satir)

ben = oku("final/sinama-k3.csv")
satir = []
for k in ("normal", "surge", "side_surge"):
    r = [x for x in ben if x["senaryo"] == k]
    a, b, c = (mean(float(x[q]) for x in r) for q in ("sabit_bekleme", "k3_64_bekleme", "k3_75_bekleme"))
    az = sum(float(x["k3_75_bekleme"]) < float(x["sabit_bekleme"]) for x in r)
    satir.append((SEN[k], s(a, 1), s(b, 1), s(c, 1), fark(a, c), f"{az} / {len(r)}"))
t_ben = tablo(["Senaryo", "Sabit bekleme (sn)", "K3 en çok 64 sn", "K3 en çok 75 sn (son)", "Sabite göre", "Sabitten iyi tohum"], satir, "tek")

kar = {(r["scenario"], r["metric"]): (float(r["fixed"]), float(r["adaptive"])) for r in oku("22-aralik/comparison.csv")}
OLCUT = [("waiting_time", "Bekleme (sn)", 2, False), ("travel_time", "Seyahat süresi (sn)", 2, False),
         ("throughput_veh_h", "Akış (araç/sa)", 0, True), ("avg_speed", "Ortalama hız (m/sn)", 2, True),
         ("stops", "Araç başına duruş", 2, False), ("queue_len_m_mean", "Ağdaki toplam kuyruk (m)", 1, False),
         ("unfinished", "Süre sonunda ağda kalan", 1, False)]


def olcut_tablosu(kar, ad):
    satir = [(e, *(f'{s(kar[k, m][0], n)} → {s(kar[k, m][1], n)}<br>{fark(*kar[k, m], ar)}' for k in SEN))
             for m, e, n, ar in OLCUT]
    return tablo([f"Ölçüt (sabit → {ad})", *SEN.values()], satir, "tek")


t_ilk = olcut_tablosu(kar, "ilk kural")
son = {(k, t): gercek(k, t) for k in SEN for t in (1, 2, 3)}
if all(son.values()):
    kar2 = {(k, m): (kar[k, m][0], mean(son[k, t][m] for t in (1, 2, 3))) for k in SEN for m, *_ in OLCUT}
    iyilesen = sum((kar2[k, m][1] > kar2[k, m][0]) == ar for k in SEN for m, _, _, ar in OLCUT)
    t_son = olcut_tablosu(kar2, "araç uyarmalı") + f"<p>28 karşılaştırmanın {iyilesen} tanesi iyileşti.</p>"
else:
    t_son = "<p>Bütün gerçek koşular bitince dolacak.</p>"

yon = oku("yon-histerezisi/yon-histerezisi-sonuclari.csv")
satir = []
for on, ad in (("fixed", "Sabit plan"), ("old", "İlk adaptif"), ("safe", "Güvenli faz geçişi"), ("direction", "Yön histerezisi")):
    w = [float(r[f"{on}_waiting_time"]) for r in yon]
    satir.append((ad, *map(s, w), s(mean(w)), "–" if on == "fixed" else fark(74.54634535937781, mean(w))))
u = [gercek("surge", t) for t in (1, 2, 3)]
i64 = [float(r["waiting_time"]) for r in oku("final/gercek-kosular-k3-64.csv") if r["scenario"] == "surge"]
satir.append(("Araç uyarmalı, K3 en çok 64 sn", *map(s, i64), s(mean(i64)), fark(74.54634535937781, mean(i64))))
satir.append(("Araç uyarmalı, K3 en çok 75 sn", *(s(x["waiting_time"]) if x else "<i>bitmedi</i>" for x in u),
              *((s(mean(x["waiting_time"] for x in u)), fark(74.54634535937781, mean(x["waiting_time"] for x in u)))
                if all(u) else ("<i>bitmedi</i>", ""))))
t_surum = tablo(["Kontrol", "Tohum 1", "Tohum 2", "Tohum 3", "Ortalama (sn)", "Sabite göre"], satir, "tek")

if len(tam) == 4:
    dusen = [a for a, x, y in tam if y < x]
    durum = (f"Araç uyarmalı kontrol, gerçek veri hattında dört senaryonun {len(dusen)} tanesinde ortalama beklemeyi "
             f"düşürdü. 12 koşunun {iyi} tanesinde bekleme sabit plandan kısa.")
else:
    durum = (f"Gerçek veri hattında 12 koşunun {biten} tanesi bitti; bunların {iyi} tanesinde bekleme sabit plandan kısa. "
             "Senaryo ortalaması için üç tohumun da bitmesi gerekiyor.")

html = f"""<!doctype html><html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Deney sonuçları: adaptif trafik sinyal kontrolü</title><style>
*{{box-sizing:border-box}}body{{margin:0;background:#fff;color:#1b1f24;font:16px/1.55 "Segoe UI",system-ui,sans-serif}}
main{{max-width:1080px;margin:auto;padding:40px 24px 64px}}h1{{font-size:30px;line-height:1.2;margin:0 0 6px;text-wrap:balance}}
h2{{font-size:20px;margin:44px 0 4px;color:#1f4e79}}p{{max-width:72ch;margin:0 0 14px}}.alt{{color:#59636e;font-size:14px}}
.durum{{background:#eff4f9;padding:16px 20px;margin:20px 0 0;font-size:18px;max-width:none}}
.kay{{overflow-x:auto}}table{{border-collapse:collapse;width:100%;font-size:14.5px;font-variant-numeric:tabular-nums}}
th{{background:#1f4e79;color:#fff;font-weight:600;text-align:right;padding:9px 12px;vertical-align:bottom}}
td{{padding:8px 12px;border-bottom:1px solid #dde2e7;text-align:right;white-space:nowrap}}
th:first-child,td:first-child{{text-align:left;font-weight:600}}.ort td{{background:#f3f5f7;font-weight:600}}
.iyi{{color:#0b6b4f;font-weight:600}}.kotu{{color:#b3361b;font-weight:600}}i{{color:#59636e}}summary{{cursor:pointer;color:#1f4e79;font-weight:600;padding:8px 0}}
</style></head><body><main>
<h1>Deney sonuçları: sabit ve adaptif sinyal kontrolü</h1>
<p class="alt">İzmit, Gazi Mustafa Kemal Bulvarı, üç kavşak. Güncelleme: {datetime.now():%d.%m.%Y %H.%M}</p>
<p class="durum">{durum}</p>
<h2>1. Son sistem: araç uyarmalı kontrol</h2>
<p>Üç tohum ortalaması, gerçek veri hattı. SUMO, Kafka, Spark ve karar servisi birlikte çalıştı.</p>{t_son}
<h2>2. Son sistem, koşu koşu</h2>
<p>Sabit değerler, aynı tohumla yapılan ana deney koşularındandır.</p>{t_gercek}
<h2>3. Son sistem, yeni tohumlarda benzetim</h2>
<p>Tohum 14–23 ortalaması. Bu tohumlar ayar yapılırken kullanılmadı. Şerit kapanması benzetimde denenmedi. Benzetimde Kafka ve Spark çalışmaz ve sonuçlar gerçek hattan iyimser çıkar.</p>{t_ben}
<h2>4. Kural nasıl gelişti: ana yol yoğunluğu</h2>
<p>Ortalama bekleme, gerçek veri hattı. Son satır bugünkü sistemdir.</p>{t_surum}
<h2>5. Geçmiş: artık kullanılmayan ilk kural</h2>
<p>İlk kural dört senaryoda da ortalama beklemeyi düşüremedi ve yerini araç uyarmalı kurala bıraktı. 24 koşuluk ana deney değiştirilmeden korunuyor.</p>
<details><summary>İlk kuralın bütün ölçütlerini göster</summary>{t_ilk}</details>
<h2>Nasıl okunmalı?</h2>
<p>Yeşil iyileşme, kırmızı kötüleşmedir; işaret, değerin arttığını ya da azaldığını gösterir. Araç uyarmalı kural, ilk sonuçlar görüldükten sonra eklendi. Talep sentetiktir ve gerçek hatta senaryo başına üç tohum vardır; sonuçlar bu koşullar için geçerlidir.</p>
</main></body></html>"""
(D / "sonuclar.html").write_text(html, encoding="utf-8", newline="\n")
print(f"{biten}/12 gerçek koşu, {iyi} iyileşme")
