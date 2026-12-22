# Teslim planı, 17-25 Aralık 2026

A (Ali): simülasyon ve kontrol. O (Onur): veri hattı ve ölçüm. Biten görevi `[x]` yapın. Commit mesajları öneridir; gerçekte yaptığınız işe göre değiştirin.

## 17 Aralık Perşembe: İki bilgisayarda da güncel sürüm çalışsın

**A**

- [ ] Yerel kopyan GitHub'ın 7 commit gerisinde: git pull yap
- [ ] .env dosyanda pencere hâlâ 12/4 sn. WINDOW=24 seconds, SLIDE=6 seconds yap, 3001 portunu koru
- [ ] Konum seçildi: GMK Bulvarı. Onur'a haber ver, OSM kutusunu sumo/net/map.osm olarak indir
- [ ] PLAN.md'yi bu takvime göre düzelt: son haftanın gün adları bir gün kaymış, isimler yerine A/B yaz

**O**

- [ ] Repoyu çek, .env dosyanı .env.example'dan yenile
- [ ] surge senaryosunu koştur, Grafana'da plan değişimini gör
- [x] analyze.py'ye kuyruk uzunluğu ekle: belge istiyor, tabloda yok. Veri *_queue.xml ve *_summary.xml içinde
- [x] Kurulumda takıldığın her şeyi README'ye yaz

Commit, A: `docs: teslim takvimini güncelle, isimleri kaldır`, `sumo: GMK Bulvarı OSM verisini ekle`

Commit, O: `analyze: kuyruk uzunluğu metriğini ekle`, `docs: kurulum sorunlarını README'ye yaz`

Hazırlık: Docker Desktop (Ali'de kurulu, yalnız açılacak); Python 3.12 (Ali'de kurulu değil); SUMO 1.28 ve netedit (Ali'de kurulu); pip ile sumolib, pandas, matplotlib

```
# Sistemi başlat
docker compose up -d --build kafka clickhouse spark decision-service grafana
# Kısa deneme koşusu
python scripts/run_experiments.py --scenarios surge --modes adaptive --seeds 1 --sim-end 1800
```

Gün bitti ölçütü: İkinizin ekranında da Grafana açık ve koşu sırasında en az bir kavşak plan değiştiriyor.

Dikkat: Harita dosyası bugün depoya girmezse yarınki ağ işi kayar.

Öğren: Kararı neden Spark vermiyor? / Pencere neden 24 saniye?

## 18 Aralık Cuma: Test ızgarası yerine gerçek üç kavşak

**A**

- [ ] build_net_from_osm.sh ile ağı üret, netedit'te şerit ve dönüşleri kontrol et
- [ ] config.yaml: tls altında K1, K2, K3 kimliklerini ve main_edges listesini gir
- [ ] gen_tls_programs.py ile üç planı üret; "iki büyük yeşil faz bulunamadı" uyarısı çıkmamalı

**O**

- [x] Hatayı gör: aynı RUN_ID ikinci kez koşunca karar servisi eski planı ve eski zamanı hatırlıyor
- [x] Simülasyon zamanı geriye gidince o koşunun durumunu sıfırla
- [x] Bunun için küçük bir test yaz
- [ ] Ali'nin ağında verinin ClickHouse'a üç kavşaktan da geldiğini doğrula

Commit, A: `sumo: OSM'den üç kavşaklı ağı üret`, `config: gerçek kavşak ve ana yol eşlemesi`, `sumo: sinyal programlarını yeni ağa göre üret`

Commit, O: `karar: koşu yeniden başlayınca durumu sıfırla`, `test: koşu sıfırlama davranışı`

Hazırlık: Yeni kurulum yok. netedit'i açıp kavşak düzenlemeyi deneyin

```
# Ağı üret
docker compose run --rm --no-deps sumo-bridge sh /sumo/build_net_from_osm.sh
# Config'ten sonra planları üret
docker compose run --rm --no-deps sumo-bridge python /scripts/gen_tls_programs.py
# Ağı düzenle
netedit sumo/net/corridor.net.xml
```

Gün bitti ölçütü: sumo-gui'de gerçek kavşaklar açılıyor ve üç sinyalin de normal, main_priority ve side_priority planı var.

Dikkat: build_net_from_osm.sh en sonda planları da üretir ve config hâlâ eski kimlikleri taşıdığı için hata verir. Ağ dosyası yine de oluşur: config'i düzeltip ikinci komutu çalıştırın. Geometri akşama kadar düzelmezse aynı üç kavşağı netedit'te gerçek mesafeleriyle elle çizin; belge OSM'yi "tercihen" istiyor.

Öğren: Edge, lane, connection ve tlLogic nedir? / Aynı RUN_ID yeniden koşunca neden uzun süre komut gitmez?

## 19 Aralık Cumartesi: Dört senaryo gerçek ağda aksın

**A**

- [x] base.rou.xml'deki yol kimliklerini yeni ağa taşı
- [x] surge ve side_surge akışlarını yeni yollara bağla
- [x] lane_closure için kapanan şeridi config'te gerçek şeritle değiştir
- [x] sumo-gui'de izle: normal senaryo akmalı, surge kuyruk yapmalı ama ağ kilitlenmemeli

**O**

- [x] scripts/system_metrics.py yaz: control_applied tablosundan gecikmenin p50 ve p95 değeri
- [x] Aynı scripte işlenen kayıt/saniye ekle
- [x] Veri sürekliliği: kavşak başına ardışık pencereler arasında boşluk var mı, say

Commit, A: `senaryo: temel talebi yeni ağa taşı`, `senaryo: ani talep ve yan yol akışları`, `senaryo: şerit kapanmasını gerçek şeride bağla`

Commit, O: `olcum: gecikme p50 ve p95 hesabı`, `olcum: kayıt/saniye ve veri boşluğu sayımı`

Hazırlık: Yeni kurulum yok

```
# Senaryoyu gözle izle
sumo-gui -c sumo/scenarios/surge.sumocfg
```

**SUMO-GUI gözlemi (sabit kontrol):** Normal koşuda akış gözlendi. Surge koşusunda gözlem sınırı 5400 sn olarak seçildi. Ek talep 2400. saniyede bitti. Ağa giriş bekleyen araç sayısı 2400, 2760, 3300 ve 4500. saniyelerde sırasıyla 173, 177, 224 ve 35 oldu. Birikim gecikmeli azaldı. 4500. saniyede batı yaklaşımındaki kuyruk hâlâ görünüyordu. Bu sayaç ağ genelinde giriş bekleyen araçları gösterir.

Gün bitti ölçütü: Dört senaryo da hatasız bitiyor ve system_metrics.py gerçek bir koşu için üç sayı basıyor.

Dikkat: Talebi adaptif kazansın diye ayarlamayın. Önce talebi sabitleyin, sonucu sonra görün.

Öğren: period="exp(0.17)" ne demek? / Watermark ne işe yarar?

## 20 Aralık Pazar: Adil sabit plan, yeni eşikler, deneme turu

**A**

- [x] Webster payıyla normal planı kur: K1 58/20, K2 46/32, K3 64/20; yan yeşiller 20 sn tabanında
- [x] Yan yeşili 20 sn tabanında tuttum; üç planın ayrıştığını üretilen XML'de gördüm
- [x] Koşulara --tripinfo-output.write-unfinished ekle
- [x] Dört kalibrasyonla eşikleri hesaplayıp config'e yaz: medium 6/4, high 11/8 (surge medyan 8.4 uyarısı korundu)

**O**

- [ ] analyze.py: bitmeyen araçları ayrı say, throughput'a katma. Yoksa sıkışan araçlar tablodan kaybolur
- [ ] Grafiklere Türkçe eksen adı, birim ve hata çubuğu
- [x] Akşam 8 koşuluk denemeyi tamamla ve çıkan tabloyu birlikte okuyun (4 senaryo × sabit/adaptif, tohum 1; yanıt/bitmemiş sayıları CSV'de)

Commit, A: `sinyal: sabit planı Webster payına göre kur`, `bridge: bitmeyen yolculukları da kaydet`, `config: eşikleri gerçek ağda yeniden belirle`

Commit, O: `analyze: bitmeyen araçları ayrı raporla`, `analyze: grafiklere birim ve hata çubuğu`

Hazırlık: Yeni kurulum yok. Akşam için bilgisayarı prizde bırakın

```
# Eşik için 4 koşu, yaklaşık 48 dk
python scripts/run_experiments.py --scenarios normal surge --modes fixed --seeds 1 2
# Eşik önerisi
docker compose run --rm --no-deps -v ./scripts:/scripts decision-service python /scripts/calibrate_thresholds.py --normal normal_fixed_seed1 normal_fixed_seed2 --surge surge_fixed_seed1 surge_fixed_seed2
# Deneme turu, 8 koşu, yaklaşık 1 sa 36 dk
python scripts/run_experiments.py --seeds 1
```

Gün bitti ölçütü: 8 koşunun tablosu hazır ve adaptif koşularda plan değişikliği kayıtlı.

Dikkat: Eşik değişince karar servisini yeniden başlatın: docker compose restart decision-service

Öğren: Histerezis neyi çözer? / Eşikler neden normal senaryodan çıkıyor?

## 21 Aralık Pazartesi: Parametreleri dondur, gece 24 koşuyu başlat

**A**

- [ ] config.yaml'ı dondur; buradan sonra eşik ve plan değişmez
- [ ] results klasöründeki eski koşuları başka yere taşı
- [ ] Rapor: problem tanımı, seçilen konum, veri ve senaryolar
- [ ] Gece 24 koşuyu başlat: 4 senaryo × 2 mod × 3 tohum, yaklaşık 4 sa 50 dk

**O**

- [x] Rapor: yazılım mimarisi ve kendi çizdiğin veri akışı diyagramı
- [ ] Rapor: harita, veri kaynağı ve kütüphaneler
- [ ] Koşu sırasında Grafana ekran görüntülerini al

Commit, A: `config: deney parametrelerini dondur`, `rapor: problem, konum ve senaryolar`

Commit, O: `rapor: mimari ve veri akışı diyagramı`, `rapor: harita, veri ve kütüphaneler`

Hazırlık: draw.io (mimari çizim için, tarayıcıda da çalışır); Windows uyku modunu bu gece kapatın

```
# 24 koşu
python scripts/run_experiments.py
```

Gün bitti ölçütü: Deney çalışıyor, ilk iki koşu dosyası results içinde. Raporun yarısı yazılı.

Dikkat: Koşulardan biri düşerse script durur. Yatmadan önce ilk iki koşunun bittiğini görün. 22 Aralık gecesi yedek gecedir.

Öğren: Neden her senaryo üç tohumla koşuyor? / Sabit ve adaptif koşuda neler aynı kalmalı?

## 22 Aralık Salı: Tabloyu çıkar, ne anlama geldiğini yaz

**A**

- [ ] 24 koşunun hepsi tam mı, araç sayıları makul mü kontrol et
- [ ] Rapor: eşik mantığı ve deney tasarımı
- [ ] Rapor: trafik sonuçları ve yüzde değişim

**O**

- [x] analyze.py'yi koştur, karşılaştırma tablosu ve grafikleri üret
- [x] system_metrics.py sonuçlarını tabloya dök: gecikme, kayıt/saniye, süreklilik
- [x] Rapor: sistem metrikleri

Commit, A: `rapor: eşik mantığı`, `rapor: deney tasarımı`, `rapor: trafik sonuçları ve yüzde değişim`

Commit, O: `sonuc: özet tablolar ve karşılaştırma grafikleri`, `rapor: sistem metrikleri`

Hazırlık: Yeni kurulum yok

```
# Analiz
python scripts/analyze.py
```

Gün bitti ölçütü: comparison.csv ve grafikler repoda. Raporda her sonuç cümlesinin yanında bir sayı var.

Dikkat: Adaptif bir senaryoda kaybederse saklamayın. Nedenini açıklamak iyi bir tartışma bölümü olur.

Öğren: Hata çubukları örtüşüyorsa ne yazarız? / Uçtan uca gecikmenin çoğu nereden geliyor?

## 23 Aralık Çarşamba: Başka bilgisayarda sıfırdan çalışsın

**A**

- [ ] Rapor: tartışma. Adaptif nerede kazandı, nerede kaybetti, neden?
- [ ] Onur README'yi izlerken sen konuşma, yalnız takıldığı yeri not al
- [ ] Bulunan simülasyon ve config sorunlarını düzelt

**O**

- [ ] Yalnız README'ye bakarak sıfırdan kur ve bir koşu yap
- [ ] README'de eksik kalan her adımı düzelt
- [ ] Rapor: veri hattının sınırlamaları

Commit, A: `rapor: tartışma bölümü`, `rapor: simülasyonun sınırlamaları`

Commit, O: `docs: README'yi temiz kurulum testine göre düzelt`, `rapor: veri hattının sınırlamaları`

Hazırlık: Docker kurulu üçüncü bir bilgisayar ayarlayın; yoksa repoyu yeni bir klasöre klonlayın; Depo gizli olduğu için o bilgisayarda GitHub girişi gerekir

```
# Yeni klasörde sıfırdan
git clone https://github.com/alhamtekn/adaptif-trafik-sinyal.git temiz-test
# Temiz klasörün içinde
cp .env.example .env
# Tek komutla başlat
docker compose up -d --build
```

Gün bitti ölçütü: README dışında hiçbir bilgi kullanmadan sistem açıldı ve bir koşu bitti.

Dikkat: Aynı bilgisayarda test ederseniz önce eski sistemi docker compose down ile kapatın, yoksa portlar çakışır. "down -v" deney verisini siler; kullanmayın.

Öğren: Adaptif kontrol neden kaybedebilir? / Bu sistemin en büyük sınırlaması ne?

## 24 Aralık Perşembe: Öğlene kadar teslim et

**A**

- [ ] Raporu baştan sona oku, sayıları comparison.csv ile karşılaştır
- [ ] Raporun PDF'ini üret
- [ ] Veri hattını Onur'a sen anlat, o soru sorsun
- [ ] Depo gizli: hocanın erişebildiğini doğrula. Teslim kuralına göre hocayı ekle ya da depoyu yeniden herkese aç

**O**

- [ ] README'de isim ya da numara kalmadığını kontrol et
- [ ] Açık PR ve birleşmemiş dal kalmasın
- [ ] Karar mantığını Ali'ye sen anlat, o soru sorsun

Commit, A: `rapor: son okuma düzeltmeleri`

Commit, O: `docs: README son hali`

Hazırlık: Yeni kurulum yok

```
# Commit sayısı, birleştirmeler hariç
git shortlog -sn --no-merges
```

Gün bitti ölçütü: Dersin teslim kanalına yüklendi, yüklenen dosya yeniden indirilip açıldı, ekran görüntüsü alındı.

Dikkat: Bugün yeni özellik yok. Yalnız düzeltme.

Öğren: Çapraz prova: sunumun beş sorusu

## 25 Aralık Cuma: Yalnız sorun çıktıysa kullan

**A**

- [ ] Teslim kaydını bir kez daha kontrol et

**O**

- [ ] Sunum için surge demosunun videosunu kaydet

Hazırlık: Hiçbir şey

Gün bitti ölçütü: Teslim 17.00'den önce sistemde görünüyor.

Öğren: Sunum ne zaman?
