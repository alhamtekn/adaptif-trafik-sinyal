# Adaptif Trafik Sinyal Kontrol Sistemi — Rapor Taslağı

> Taslak. Her sayı `docs/rapor/22-aralik/` altındaki ölçüm dosyalarından (`comparison.csv`, `summary_runs.csv`, `sistem-metrikleri-ana-deney.txt`) alınmıştır; ölçülmemiş hiçbir değer eklenmemiştir. Bölüm başlıklarındaki (A) ve (O) işareti o bölümün hangi ekip üyesinin alanına girdiğini gösterir: (A) simülasyon ve kontrol, (O) veri hattı ve ölçüm. Sunumda her iki üye de kendi bölümünü anlatabilmelidir.

## 1. Özet

Bu çalışma İzmit GMK Bulvarı'ndaki üç sinyalli kavşakta **sabit süreli** ile **adaptif** sinyal kontrolünü aynı koşullarda karşılaştırır. Trafik SUMO ile simüle edilir; sinyal kararları gerçek zamanlı bir veri hattı (Kafka → Spark → ClickHouse → karar servisi → Grafana) üzerinden üretilir. Dört senaryo, iki mod ve üç tohumla toplam 24 koşu alınmıştır (her biri 3.600 simülasyon saniyesi). Sonuç: kullandığımız parametrelerle adaptif kontrol dört senaryoda da ortalama bekleme süresini düşürmedi; ana yol yoğunluğu senaryosunda belirgin biçimde kötüleşti. Bulgu olduğu gibi raporlanmıştır; sonucu iyi göstermek için eşik veya talep değiştirilmemiştir.

## 2. Problem ve Amaç (A)

Sinyalize kavşaklarda sabit süreli planlar, talep gün içinde dalgalandığında verimsiz kalabilir. Adaptif kontrol, anlık kuyruk ölçümüne göre yeşil paylaşımını kaydırarak bu dalgalanmaya uyum sağlamayı hedefler. Amacımız, kontrollü bir simülasyon ortamında adaptif kontrolün sabit plana göre bekleme, kuyruk ve tamamlanan yolculuk sayısı gibi ölçütlerde fark yaratıp yaratmadığını ölçmektir. Soru "adaptif her zaman daha iyi midir" değil, "bizim kurduğumuz adaptif politika, iyi kalibre edilmiş bir sabit plana karşı ne yapıyor" sorusudur.

## 3. Konum ve Veri Kaynağı (A/O)

Çalışma alanı İzmit GMK Bulvarı üzerindeki üç ardışık kavşaktır:

- **K1 — Kavaklar Caddesi**
- **K2 — Adnan Menderes Bulvarı**
- **K3 — Yahyakaptan**

Ağ gerçek yol geometrisinden türetilmiştir. Sabit plan yeşilleri Webster yöntemiyle kalibre edilmiştir (normal plan, ana/yan yeşil saniyeleri): K1 58/20, K2 46/32, K3 64/20; çevrim süresi 90 saniye. Bu değerler 21 Aralık'ta donduruldu ve sonrasında değiştirilmedi.

## 4. Sistem Mimarisi (O)

Tüm akış `docs/rapor/mimari-veri-akisi.svg` diyagramında, anlatımı `docs/rapor/mimari.md` dosyasında verilmiştir. Özet akış:

1. **sumo-bridge**, SUMO'ya TraCI ile bağlanan tek servistir; kavşak durumunu okur ve `traffic-raw` konusuna yazar. Kararı kendisi vermez; yalnızca gelen komutu uygular.
2. **Spark**, `traffic-raw` akışını 24 saniyelik pencereyle (6 saniyede bir kayan) **yalnızca analiz eder**; kuyruk metriklerini `tls-metrics` konusuna ve ClickHouse `tls_metrics` tablosuna yazar.
3. **Karar servisi**, `tls-metrics`'i okur, **kararı verir** ve komutu `signal-commands` konusuna ve ClickHouse `decisions` tablosuna yazar.
4. sumo-bridge komutu uygular, uygulanan durumu `control-applied` konusuna yazar; Spark bunu da ClickHouse `control_applied` tablosuna aktarır.
5. **Grafana**, ClickHouse'tan okuyarak panoları besler.

Ödev belgesinin istediği **analiz/karar ayrımı** burada mimari düzeyde korunmuştur: Spark hiçbir karar vermez, karar servisi hiçbir ham analiz yapmaz. `tls_metrics` tablosu `ReplacingMergeTree(inserted_at)` kullanır (sorguda `FINAL`), böylece aynı pencere için tekrarlı satırlar tekilleştirilir; `decisions` ve `control_applied` tabloları `MergeTree` kullanır.

## 5. Kontrol Mantığı (A)

Karar servisi kuyruk uzunluğuna göre bir **yoğunluk seviyesi** belirler ve histerezis uygular:

- **Orta** seviye: giriş eşiği 6, çıkış eşiği 4.
- **Yüksek** seviye: giriş eşiği 11, çıkış eşiği 8.

Ayrı giriş/çıkış eşikleri, sayım eşiğin çevresinde oynadığında seviyenin sürekli gidip gelmesini (salınımı) engeller. Bir seviyenin kabul edilmesi için ölçümün **üç ardışık pencerede** aynı yönü göstermesi ve önceki değişimden bu yana en az **90 simülasyon saniyesi** geçmiş olması gerekir.

Seviyeye göre plan seçimi:
- **Düşük** → normal (Webster) plan.
- **Orta** → mevcut planı koru (normal plana geri salınımı önlemek için).
- **Yüksek** → kuyruğun ağır olduğu yöne göre ana-öncelik ya da yan-öncelik planı. Öncelik planı yeşili 15 saniye kaydırır (shift_s = 15); çevrim yine 90 saniyede sabit kalır.

Her iki mod da aynı normal planla başlar. Sabit modda karar servisi erkenden döner; plan hiç değişmez.

## 6. Deney Tasarımı (A)

- **Senaryolar (4):** normal, ana yol yoğunluğu (surge; ana yolda 1200–2400 sn arası yoğunluk), yan yol yoğunluğu (side_surge), şerit kapanması (lane_closure; 900–2700 sn arası bir şerit kapalı).
- **Modlar (2):** sabit, adaptif.
- **Tohumlar (3):** 1, 2, 3.
- **Toplam:** 4 × 2 × 3 = **24 koşu**, her biri 3.600 simülasyon saniyesi, 5× hızda.

Köprü, dur çizgisinden en çok 150 m geriye kadar (daha yakın bir sinyal varsa ona kadar) duran araçları kuyruk olarak sayar. Her koşuda SUMO tripinfo kaydından tamamlanan yolculuklar ve süre sonuna kadar biriken bitmemiş yolculuklar birlikte alınır; simülasyona henüz girmemiş araçlar bu sayımlara dahil edilmez.

## 7. Trafik Sonuçları (A/O)

Değerler üç tohumun ortalamasıdır. Yüzde değişim `(adaptif − sabit) / sabit × 100` ile hesaplanır; düşük değerin iyi olduğu metriklerde iyileşme sütunu ters işaret kullanır (`scripts/analyze.py`, `LOWER_BETTER`).

### 7.1 Bekleme, seyahat süresi ve tamamlanan yolculuk

| Senaryo | Sabit bekleme (sn) | Adaptif bekleme (sn) | Bekleme değişimi | Sabit seyahat (sn) | Adaptif seyahat (sn) | Tamamlanan (sabit→adaptif) | Bitmeyen (sabit→adaptif) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Normal | 25,48 | 47,60 | +%86,8 | 122,11 | 149,37 | 6.303 → 6.212 | 235 → 326 |
| Ana yol yoğunluğu | 74,55 | 247,12 | +%231,5 | 190,04 | 355,92 | 7.052 → 5.384 | 341 → 1.346 |
| Yan yol yoğunluğu | 33,18 | 33,70 | +%1,6 | 126,86 | 126,91 | 7.179 → 7.098 | 304 → 385 |
| Şerit kapanması | 30,58 | 31,34 | +%2,5 | 129,07 | 129,11 | 6.238 → 6.254 | 300 → 284 |

### 7.2 Kuyruk ölçütleri

| Senaryo | Ortalama kuyruk (araç) sabit→adaptif | En yüksek kuyruk (araç) sabit→adaptif | En yüksek kuyruk uzunluğu (m) sabit→adaptif |
|---|---:|---:|---:|
| Normal | 15,46 → 28,76 | 69,3 → 101,3 | 231,22 → 233,31 |
| Ana yol yoğunluğu | 51,06 → 151,38 | 157,7 → 441,0 | 236,33 → 254,63 |
| Yan yol yoğunluğu | 23,06 → 23,40 | 68,7 → 81,0 | 298,73 → 218,53 (iyileşme %26,8) |
| Şerit kapanması | 18,67 → 18,94 | 72,3 → 73,0 | 228,64 → 198,56 (iyileşme %13,2) |

### 7.3 Okuma

- Adaptif kontrolün ortalama beklemesi **dört senaryoda da arttı**. En büyük kötüleşme ana yol yoğunluğunda: bekleme +%231,5, saatlik akış −%23,7 (2.350,7 → 1.794,7 araç/sa), ortalama kuyruk neredeyse üçe katlandı (51,06 → 151,38), bitmemiş araç sayısı 341'den 1.346'ya çıktı.
- Yan yol yoğunluğu ve şerit kapanmasında ortalama ölçütler neredeyse başabaş; bu iki senaryoda adaptif kontrol **en yüksek kuyruk uzunluğunu** düşürdü (sırasıyla %26,8 ve %13,2) ve şerit kapanmasında bitmeyen araç sayısını %5,3 azalttı. Yani adaptif, en kötü anın tepe kuyruğunu kırpabiliyor ama ortalamada bunu kazanca çeviremiyor.
- Üç tohum betimsel karşılaştırma sağlar; grafiklerde hata çubukları tohumlar arası standart sapmayı gösterir (`fig_*.png`).

## 8. Sistem Ölçümü (O)

Adaptif koşular 5× hızda, bir bölümü ikişerli ortak altyapıda çalıştırıldı. 12 ana adaptif koşuda **137 uygulanmış komut** bulundu. Koşu bazında:

- Uçtan uca gecikme **p50 2.617–3.020 ms**, **p95 2.821–3.282 ms**.
- Bu gecikmenin büyük kısmı karar aşamasından gelir (karar p50 ≈ 2.430–2.826 ms).
- İşleme hızı 0,52 metrik satırı/simülasyon saniyesi.
- Üç kavşak × 12 koşunun **36 zaman dizisinde** betiğin ölçütüne göre **pencere boşluğu yoktu**.

Satır/saniye ve pencere kayması `scripts/system_metrics.py` içinde simülasyon zamanına göre hesaplanır. Farklı eşzamanlı yükler altında ölçülen değerler tek bir "sistem performansı" sayısı olarak yorumlanmaz. Ayrıntı: `docs/rapor/22-aralik/sistem-metrikleri-ana-deney.txt`.

## 9. Tartışma: Adaptif Neden Kaybetti? (A/O)

Bu bir ölçüm hatası değil; kurduğumuz politikanın bir zayıflığıdır. Kod ve komut sayıları üç olası nedeni destekliyor:

1. **Yön histerezisinin olmaması (A).** Karar servisi yüksek seviyede ana-öncelik mi yan-öncelik mi planı seçeceğine o anki ortalama kuyruğa bakarak karar verir (`services/decision/decision.py`, `target_program`). Seviye histerezisi var ama yön seçimi için histerezis yok. Bu, iki yön arasında gecikmeli bir "kovalamaca" yaratabilir: kontrol hep bir önceki pencerenin ağır yönünü kovalar.
2. **Orta seviyede planı koruma (A).** Orta seviyede plan korunduğu için, kuyruk 4'ün altına inene kadar denetleyici dengeli normal plana dönemez; yük arttığında kontrol dengesiz planda sıkışabilir.
3. **Güçlü sabit taban (A/O).** Webster ile kalibre edilmiş sabit plan güçlü bir referanstır; ortalama talepte onu geçmek zordur.

En çarpıcı destekleyici kanıt **kararlılık farkı**dır. Ana yol yoğunluğunda sabit mod tohumlar arası tutarlıyken adaptif mod çok oynaktır (ortalama kuyruk araç sayısı, tohum 1/2/3):

| Mod | Tohum 1 | Tohum 2 | Tohum 3 |
|---|---:|---:|---:|
| Sabit | 65,3 | 31,7 | 56,1 |
| Adaptif | 104,4 | 182,1 | 167,7 |

Adaptif koşularda tamamlanan yolculuk da tohuma göre 1.543–2.102 arasında değişir; sabit modda 2.265–2.430. Bu oynaklık başlı başına bir bulgudur: mevcut politika yük altında güvenilir değildir.

## 10. Sınırlamalar

### 10.1 Veri hattı (O)

- Sistem ölçümleri farklı eşzamanlı yükler altında alındı; bu yüzden gecikme ve satır/saniye değerleri koşu bazında yorumlanmalı, tek bir sistem skoru olarak toplanmamalıdır.
- Uçtan uca gecikme (p50 ≈ 2,6–3,0 s) büyük ölçüde karar aşamasından gelir. 90 simülasyon saniyelik minimum kontrol aralığına göre bu gecikme kararın doğruluğunu etkilemez, ama gerçek zamanlı bir dağıtımda bütçelenmesi gerekir.
- Kuyruk 150 m'lik bir ufukla sayılır; bu ufku aşan kuyruklar olduğunda gerçek kuyruk bundan uzun olabilir.

### 10.2 Simülasyon ve deney (A)

- Senaryo başına yalnızca üç tohum var; sonuçlar betimseldir, istatistiksel anlamlılık iddiası yoktur.
- Talep profilleri ve şerit kapanması pencereleri elle tanımlanmıştır; gerçek sahadaki talep daha değişkendir.
- Adaptif politika tek bir eşik/plan kümesiyle sınanmıştır; sonuç bu parametrelere özeldir, "adaptif kontrol genel olarak kötüdür" anlamına gelmez.

## 11. Sonuç

Kurulan gerçek zamanlı veri hattı 24 koşuyu kayıpsız işledi (36 zaman dizisinde boşluk yok) ve analiz/karar ayrımını korudu. Trafik tarafında ise, bu parametrelerle adaptif kontrol iyi kalibre edilmiş sabit plana karşı ortalamada üstünlük sağlamadı; ana yol yoğunluğunda belirgin biçimde geriledi ve yük altında kararsızlaştı. İki senaryoda tepe kuyruğu düşürmesi, politikanın yön seçimi ve seviye geçişi iyileştirilirse ilerleme potansiyeli olduğunu gösterir. Bulgular olduğu gibi raporlanmıştır.

## 12. Üçüncü Taraf Yazılımlar

- **SUMO / TraCI** — trafik simülasyonu ve köprü bağlantısı.
- **Apache Kafka** — servisler arası akış (4 konu: `traffic-raw`, `tls-metrics`, `signal-commands`, `control-applied`).
- **Apache Spark** — akış analizi (pencere/kayma ile kuyruk metrikleri).
- **ClickHouse** — metrik ve karar depolama (`tls_metrics`, `decisions`, `control_applied`).
- **Grafana** — panolar.
- **Docker Compose** — servis orkestrasyonu.
- **Python** (analyze/sistem ölçümü betikleri) — `scripts/analyze.py`, `scripts/system_metrics.py`.
