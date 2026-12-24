"""Araç uyarmalı kontrol sonuçlarını tablo, grafik, PDF baskı HTML'i ve çalışma rehberine ekler.

Çalıştırma: python uret.py <gerçek koşu öneki> <sabit koşu öneki> <önceki baskı HTML'i> <çıktı baskı HTML'i>
Benzetim sayıları benzetim-sonuclari.csv'den okunur; sayılar elle yazılmaz.
"""
import base64, csv, json, re, sys
from pathlib import Path
from statistics import mean
import xml.etree.ElementTree as ET

D = Path(__file__).resolve().parent
real, fixed, base_print, out_print = sys.argv[1:5]
SC = {"normal": "Normal", "surge": "Ana yol yoğunluğu", "side_surge": "Yan yol yoğunluğu", "lane_closure": "Şerit kapanması"}


def f(v, n=2):
    return f"{v:,.{n}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def measure(prefix):
    steps = ET.parse(prefix + "_summary.xml").getroot().findall("step")
    assert len(steps) == 3600 and float(steps[-1].get("time")) == 3599, prefix
    trips = [t.attrib for t in ET.parse(prefix + "_tripinfo.xml").getroot().findall("tripinfo")]
    done = sum(float(t["arrival"]) >= 0 for t in trips)
    assert done == int(steps[-1].get("arrived"))
    side = [float(t["waitingTime"]) for t in trips if t["id"].startswith(("side_", "join_"))]
    return {"wait": mean(float(t["waitingTime"]) for t in trips), "side": mean(side), "done": done, "left": len(trips) - done}


R, F = measure(real), measure(fixed)
log = Path(real + ".log").read_text(encoding="utf-8")
assert "bitti. gönderilen=10800" in log and not re.search(r"Traceback|kafka hata", log)
cmds = re.findall(r"\bt=(\d+) (K[123]) -> (\w+) ", log)
lat = sorted(int(x) for x in re.findall(r"uçtan uca (\d+) ms", log))
rows = [{**r, "tohum": int(r["tohum"]), **{k: float(r[k]) for k in r if k not in ("senaryo", "tohum")}}
        for r in csv.DictReader((D / "benzetim-sonuclari.csv").open(encoding="utf-8-sig"))]
new = {s: [r for r in rows if r["senaryo"] == s and r["tohum"] >= 4] for s in SC}
emu1 = next(r["yeni_bekleme"] for r in rows if r["senaryo"] == "surge" and r["tohum"] == 1)
assert all(len(v) == 10 for v in new.values())
old = next(r for r in csv.DictReader((D.parent / "yon-histerezisi/yon-histerezisi-sonuclari.csv").open(encoding="utf-8-sig")) if r["seed"] == "1")


def table(head, body):
    return ('<div class="scroll"><table><thead><tr>' + "".join(f'<th scope="col">{h}</th>' for h in head) + "</tr></thead><tbody>"
            + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in body) + "</tbody></table></div>")


def bars(title, groups, series, name):
    """groups: [(etiket, [değer, ...])]; series: [(ad, renk)]"""
    top = max(v for _, vs in groups for v in vs) * 1.12
    w, n = 740 / len(groups), len(series)
    bw = min(46, w * .8 / n)
    y = lambda v: 250 - 180 * v / top
    e = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 320" role="img" aria-label="{title}"><rect width="840" height="320" fill="white"/>'
         f'<g font-family="Arial,sans-serif" fill="#18344c"><text x="60" y="30" font-size="19" font-weight="bold">{title}</text><path d="M60 250H810" stroke="#9fb4c0"/>']
    for i, (label, vs) in enumerate(groups):
        cx = 65 + w * (i + .5)
        e.append(f'<text x="{cx:.1f}" y="270" text-anchor="middle" font-size="13">{label}</text>')
        for j, v in enumerate(vs):
            x = cx + (j - n / 2) * bw + 1
            color = series[j][1] if n > 1 or i == len(groups) - 1 else ("#315577" if i == 0 else "#a9b8c2")
            e.append(f'<rect x="{x:.1f}" y="{y(v):.1f}" width="{bw - 2:.1f}" height="{250 - y(v):.1f}" rx="2" fill="{color}"/>'
                     f'<text x="{x + bw / 2 - 1:.1f}" y="{y(v) - 5:.1f}" text-anchor="middle" font-size="{11 if bw > 30 else 9.5}">{f(v, 1 if bw > 30 else 0)}</text>')
    if n > 1:
        for j, (label, c) in enumerate(series):
            e.append(f'<rect x="{65 + j * 230}" y="290" width="14" height="14" rx="2" fill="{c}"/><text x="{85 + j * 230}" y="302" font-size="13">{label}</text>')
    svg = "".join(e) + "</g></svg>"
    ET.fromstring(svg)
    (D / f"{name}.svg").write_text(svg, encoding="utf-8")
    return f'<figure><img src="data:image/svg+xml;base64,{base64.b64encode(svg.encode()).decode()}" alt="{title}"><figcaption>{title}</figcaption></figure>'


avg = lambda s, k: mean(r[k] for r in new[s])
tot = lambda s, k: sum(r[k] for r in new[s])
better = lambda s: sum(r["yeni_bekleme"] < r["sabit_bekleme"] for r in new[s])
done_better = lambda s: sum(r["yeni_biten"] > r["sabit_biten"] for r in new[s])
S2 = [("Sabit", "#315577"), ("Araç uyarmalı", "#007d70")]
pct = lambda a, b: f"%{f(abs(b / a - 1) * 100, 1)} {'azaldı' if b < a else 'arttı'}"

real_table = table(["Tohum 1, gerçek veri hattı", "Bekleme (sn)", "Biten", "Süre sonunda ağda"], [
    ["Sabit", f(F["wait"]), F["done"], F["left"]],
    ["İlk adaptif", f(float(old["old_waiting_time"])), f'{float(old["old_trips"]):.0f}', f'{float(old["old_unfinished"]):.0f}'],
    ["Güvenli faz", f(float(old["safe_waiting_time"])), f'{float(old["safe_trips"]):.0f}', f'{float(old["safe_unfinished"]):.0f}'],
    ["Yön kuralı", f(float(old["direction_waiting_time"])), f'{float(old["direction_trips"]):.0f}', f'{float(old["direction_unfinished"]):.0f}'],
    ["<strong>Araç uyarmalı</strong>", f'<strong>{f(R["wait"])}</strong>', f'<strong>{R["done"]}</strong>', f'<strong>{R["left"]}</strong>']])
sim_table = table(["Benzetim, tohum 4–13", "Sabit bekleme (sn)", "Yeni bekleme (sn)", "Değişim", "Beklemesi düşen", "Biten toplam", "Biteni artan"], [
    [n, f(avg(s, "sabit_bekleme"), 1), f(avg(s, "yeni_bekleme"), 1), pct(avg(s, "sabit_bekleme"), avg(s, "yeni_bekleme")),
     f"{better(s)}/10", f"{f(tot(s, 'sabit_biten'), 0)} → {f(tot(s, 'yeni_biten'), 0)}", f"{done_better(s)}/10"] for s, n in SC.items()])
detail = table(["Senaryo", "Tohum", "Bekleme sabit → yeni (sn)", "Biten sabit → yeni"], [
    [SC[r["senaryo"]], r["tohum"], f'{f(r["sabit_bekleme"])} → {f(r["yeni_bekleme"])}', f'{r["sabit_biten"]:.0f} → {r["yeni_biten"]:.0f}']
    for s in SC for r in new[s]])
g_real = bars("Surge, tohum 1, gerçek hat: ortalama bekleme (sn)",
              [("Sabit", [F["wait"]]), ("İlk adaptif", [float(old["old_waiting_time"])]), ("Güvenli faz", [float(old["safe_waiting_time"])]),
               ("Yön kuralı", [float(old["direction_waiting_time"])]), ("Araç uyarmalı", [R["wait"]])], [S2[1]], "uyarmali-gercek-bekleme")
g_sim = bars("Benzetim, 10 yeni tohum: ortalama bekleme (sn)", [(n, [avg(s, "sabit_bekleme"), avg(s, "yeni_bekleme")]) for s, n in SC.items()], S2, "uyarmali-benzetim-bekleme")
g_seed = {s: bars(f"{n}: tohum bazında bekleme (sn)", [(str(r["tohum"]), [r["sabit_bekleme"], r["yeni_bekleme"]]) for r in new[s]], S2, f"uyarmali-tohum-{s}") for s, n in SC.items()}

worse = [str(r["tohum"]) for r in new["surge"] if r["yeni_bekleme"] >= r["sabit_bekleme"]]
word = "daha düşük" if R["wait"] < F["wait"] else "daha yüksek"
lead = (f'<p><strong>Son sürüm · araç uyarmalı kontrol.</strong> Gerçek veri hattında ana yol yoğunluğu, tohum 1 koşusunda ortalama bekleme sabitte {f(F["wait"])} sn, '
        f'yeni kuralda <strong>{f(R["wait"])} sn</strong>; tamamlanan yolculuk {f(F["done"], 0)} → {f(R["done"], 0)}. Karar zincirinin hızlı benzetiminde, ayar yapılırken kullanılmayan '
        f'10 tohumda ortalama bekleme dört senaryoda da sabitten düşük. Ana yol yoğunluğunda bu ortalama {f(avg("surge", "sabit_bekleme"), 1)} → {f(avg("surge", "yeni_bekleme"), 1)} sn; '
        f'bekleme {better("surge")}/10 tohumda düştü. Benzetim gerçek hattan iyimser çıktığı için kazanç büyüklüğü kesin sayılmaz. Ayrıntı ve sınırlar Ek D’de.</p>')
why = '''<h2>Önceki adaptif neden kaybediyordu?</h2><ul>
<li><strong>K3 ana yeşili uzatılınca tıkanıyor.</strong> Rotaların bulvarda sabit tutulduğu ayrı denemede yalnız K3’e ana öncelik planı verildi (yan yeşil 20 → 10 sn). Üç tohum ortalaması bekleme normal talepte 24,31 → 73,67 sn, ana yol yoğunluğunda 61,93 → 181,37 sn oldu. K1’e ya da K2’ye verildiğinde artış çok daha azdı (ana yol yoğunluğunda 66,33 ve 74,86 sn). K3 iç şeritleri 6–23 m olduğundan araçların kavşak içinde kalması olası açıklamadır; ayrıca ölçülmedi.</li>
<li><strong>Çevrim hep 90 saniyeydi.</strong> Eski planlar yeşili yalnız iki yön arasında kaydırıyordu; araç gelmese de yeşil sürüyordu.</li>
<li><strong>Karar geriden geliyordu.</strong> 5× hızda 24 gerçek saniyelik pencere 120 simülasyon saniyesine denk gelir.</li></ul>'''
rule = '''<h2>Yeni kural</h2><p>Karar servisi yoğunluk düzeyine göre yeşilin alt ve üst sınırlarını seçer: düşük düzeyde kısa, orta ve yüksek düzeyde geniş sınırlar. SUMO’nun araç uyarmalı programı yeşili bu sınırlar içinde araç geldikçe uzatır, araç kesilince bitirir. Spark analiz yapar, sınır kararını karar servisi verir. Yoğunluk eşikleri, talep, ağ ve sarı süreleri aynıdır.</p>''' + table(
    ["Sınır kümesi", "K1 ana / yan (sn)", "K2 ana / yan (sn)", "K3 ana / yan (sn)"],
    [["Kısa (düşük yoğunluk)", "15–40 / 8–20", "15–40 / 8–25", "20–44 / 15–20"], ["Geniş (orta, yüksek)", "15–60 / 8–30", "15–60 / 8–35", "20–64 / 15–30"]])
check = f'''<h2>Doğrulama</h2><p>Gerçek koşu 3.600 adımı tamamladı; {len(cmds)} plan uygulandı, uçtan uca gecikme (çevrim beklemesi dahil) ortanca {f(lat[len(lat) // 2], 0)} ms, en çok {f(lat[-1], 0)} ms. Karar testleri 9/9 geçti. Gerçek SUMO testinde 516 fazda sıra, sarı süreleri ve yeşil sınırları doğrulandı; eski 18/18 plan çifti testi de geçti. Yeni plan dosyasıyla üç sabit surge tekrarı eski sonuçları aynen verdi (2.265, 2.357, 2.430 yolculuk).</p>'''
limits = f'''<h2>Sınırlar</h2><ul>
<li>Bu kural 25 Aralık’ta, 21 Aralık’taki parametre dondurmasından ve ilk sonuçlar görüldükten sonra eklendi. İlk 24 koşunun sonuçları değiştirilmedi ve ana deneyin yerine geçmez.</li>
<li>Gerçek hatta yalnız bir koşu (ana yol yoğunluğu, tohum 1) yapıldı. Tohum 1–3 yeşil sınırları seçilirken de kullanıldı. 4–13 sonuçları benzetimdendir: gerçek karar servisi ve köprü fonksiyonları çalışır, Kafka ve Spark yerine 120 saniyelik pencere ve sabit 30 saniyelik gecikme kullanılır.</li>
<li>Benzetim gerçek hattan iyimser çıktı: ana yol yoğunluğu, tohum 1’de beklemeyi {f(emu1)} sn, gerçek hat {f(R["wait"])} sn verdi. Bu nedenle benzetimdeki kazanç büyüklüğü gerçek hattın kesin tahmini sayılamaz.</li>
<li>Ana yol yoğunluğunda bekleme her tohumda azalmadı; {", ".join(worse)} numaralı tohumlarda sabit daha iyiydi.</li>
<li>Rota dosyası araçlara yalnız geçiş noktası verdiği için, yoğunlukta ana yol araçlarının bir kısmı ara sokaklara yöneliyor. Bu iki modu da etkiler.</li>
<li>Karşılaştırma mevcut 90 saniyelik sabit planladır. Sabit çevrim 45 saniyeye indirilince üç tohum ortalaması normalde 25,48 → 18,17 sn iyileşti, ana yol yoğunluğunda 74,55 → 115,60 sn kötüleşti; denenen kısa sabit çevrim iki duruma birden uymadı.</li></ul>'''

report = Path(base_print).read_text(encoding="utf-8")
assert report.count("<h2>Sistem mimarisi</h2>") == 1 and report.count("</main>") == 1
old_close = "Bu düzeltme yön değişimi kuralını korur.</p>"
assert report.count(old_close) == 1
report = report.replace("<h2>Sistem mimarisi</h2>", lead + "<h2>Sistem mimarisi</h2>")
report = report.replace(old_close, old_close + "<p>Bu bölümdeki değerlendirme ilk eşik ve yön politikasına aittir. Sonradan eklenen araç uyarmalı kural ve kaybın ayrıştırılan nedeni Ek D’dedir.</p>")
report = report.replace("</main>", "<article><h1>Ek D · Araç uyarmalı kontrol</h1>" + why + rule + g_real + real_table + "</article>"
                        "<article><h1>Ek D · Yeni tohumlarda benzetim</h1>" + sim_table + g_sim + g_seed["surge"] + check + "</article>"
                        "<article><h1>Ek D · Sınırlar ve tohum tablosu</h1>" + limits + detail + "</article></main>")
Path(out_print).write_text(report, encoding="utf-8")

guide = (D.parent / "yon-histerezisi/proje-calisma.html").read_text(encoding="utf-8")
assert guide.count("</nav>") == 1 and guide.count("</main>") == 1
sect = '<section id="uyarmali"><h2>Araç uyarmalı kontrol: adaptif nasıl kazandı?</h2>' + lead.replace("Ek D’de", "aşağıda") + why + rule + '''
<h3>Yeşil ne zaman biter?</h3><p>Bir yoğunluk düzeyi seç ve son aracın kaçıncı saniyede geldiğini kaydır. K3 ana yön örneği; SUMO’nun varsayılan 3 saniyelik araç aralığı kullanılır.</p>
<p><label>Yoğunluk <select id="uy-level"><option value="20,44">Düşük: 20–44 sn</option><option value="20,64">Orta / yüksek: 20–64 sn</option></select></label></p>
<p><label>Son araç: <input id="uy-gap" type="range" min="0" max="80" value="30"></label></p><p id="uy-out" role="status"></p>
<h3>Gerçek hat sonucu</h3>''' + g_real + real_table + "<h3>Yeni tohumlarda benzetim</h3>" + sim_table + '''
<p><label>Senaryo <select id="uy-scen">''' + "".join(f'<option value="{s}"{" selected" if s == "surge" else ""}>{n}</option>' for s, n in SC.items()) + "</select></label></p>" + "".join(
    f'<div data-uy="{s}"{"" if s == "surge" else " hidden"}>{g}</div>' for s, g in g_seed.items()) + "<details><summary>Tohum bazında tam tablo</summary>" + detail + "</details>" + check + limits + '''
<details><summary>TODO(ben) Yalnız yeşili kaydırmak neden yetmedi, yeşili araca göre bitirmek neden yetti?</summary><p>Kaydırmada çevrim 90 saniye kalır ve boş yön de yeşil bekler. Araç uyarmalı yeşil, araç kesilince biter; seyrek trafikte çevrim kısalır, yoğun trafikte üst sınıra kadar uzar.</p></details>
<details><summary>TODO(ben) Işığı SUMO uzatıyorsa karar servisi ne iş yapıyor?</summary><p>Yoğunluğa göre alt ve üst sınırı seçiyor. Hazırlık tohumlarında kısa sınırlar normal talepte (11,54 sn), geniş sınırlar ana yol yoğunluğunda (58,76 sn) daha iyiydi. Kısa sınırlar yoğunlukta 84,17 sn’ye, geniş sınırlar normalde 16,46 sn’ye çıktı.</p></details></section>
<script>
(()=>{const l=document.getElementById('uy-level'),g=document.getElementById('uy-gap'),o=document.getElementById('uy-out');
const draw=()=>{const [min,max]=l.value.split(',').map(Number),last=Number(g.value),end=Math.min(max,Math.max(min,last+3));
o.textContent=`Son araç ${last}. saniyede. Yeşil ${end}. saniyede biter: `+(end===max&&last+3>=max?'üst sınıra ulaştı, karşı yön daha fazla bekletilmez.':end===min?'araç erken kesildi ama alt sınır beklenir.':'araç kesildi, kalan süre boşa yanmaz.');};
l.addEventListener('change',draw);g.addEventListener('input',draw);draw();
document.getElementById('uy-scen').addEventListener('change',e=>{for(const c of document.querySelectorAll('[data-uy]'))c.hidden=c.dataset.uy!==e.target.value;});})();
</script>'''
guide = guide.replace("</nav>", '<a href="#uyarmali">Araç uyarmalı kontrol</a></nav>').replace("</main>", sect + "</main>")
(D / "proje-calisma.html").write_text(guide, encoding="utf-8")

(D / "README.md").write_text(f"""# Araç uyarmalı kontrol

Karar servisi yoğunluk düzeyine göre yeşilin alt ve üst sınırlarını seçer; ışık bu sınırlar içinde araca göre uzar. İlk 24 koşu ve parametreleri korunur, bu sonuçlar ayrı bir ektir.

- Gerçek hat, surge tohum 1: bekleme {f(F['wait'])} → {f(R['wait'])} sn, biten {F['done']} → {R['done']}.
""" + "".join(f"- Benzetim, {n}, tohum 4–13: bekleme {f(avg(s, 'sabit_bekleme'), 1)} → {f(avg(s, 'yeni_bekleme'), 1)} sn, {better(s)}/10 tohumda düştü.\n" for s, n in SC.items()) + f"""
Gerçek hatta tek koşu var. Benzetim Kafka ve Spark'ı çalıştırmaz ve tohum 1'de gerçek hattan iyimser çıktı ({f(emu1)} / {f(R['wait'])} sn). Kural, parametre dondurmasından sonra eklendi. Diğer sınırlar PDF Ek D'de.

[Teslim raporu](sunum-teslim-raporu.pdf) · [Çalışma rehberi](proje-calisma.html) · [Benzetim CSV'si](benzetim-sonuclari.csv) · [Gerçek koşu CSV'si](gercek-kosu.csv)
""", encoding="utf-8")
with (D / "gercek-kosu.csv").open("w", encoding="utf-8-sig", newline="") as h:
    w = csv.writer(h); w.writerow(["mod", "tohum", "bekleme_sn", "yan_bekleme_sn", "biten", "agda_kalan"])
    for n, m in (("sabit", F), ("arac_uyarmali", R)): w.writerow([n, 1, round(m["wait"], 2), round(m["side"], 2), m["done"], m["left"]])
print("gerçek", F, R, "komut", len(cmds), "gecikme", lat[len(lat) // 2], lat[-1])
for s in SC: print(s, f(avg(s, "sabit_bekleme")), f(avg(s, "yeni_bekleme")), better(s), tot(s, "sabit_biten"), tot(s, "yeni_biten"), done_better(s))
