# Öğrenme rehberi, 17-25 Aralık

Her gün: önce kendi kısmını derin, sonra diğerinin kısmını temel düzeyde çalış. Kod satırları değişebilir; satır numarası yerine verilen metni dosyada ara. Claude'un o gün gerçekten ne yaptığı `docs/ogrenme/` klasöründeki günlük ders notlarında.

## 17 Aralık Perşembe: Büyük resim: bir ölçüm sistemi nasıl dolaşıyor?

Bugün Claude sistemi başlatır, hataları okur ve kuyruk metriğini ekler. Siz ekranda akışı izleyip her durağın adını öğrenirsiniz.

**Ali, derin**

- SUMO trafiği saniye saniye ilerletir. Bridge her adımda TraCI ile her kavşaktan duran araç sayısı, hız ve bekleme süresini okur.
- Bridge iki yönlü çalışır: ölçümü Kafka'ya yazar, gelen plan komutunu SUMO'ya uygular. SUMO'ya bağlanan tek servis odur.

**Ali'nin kısmı, diğeri için temel:** Ali'nin tarafı trafiğin kendisi: SUMO yolu ve araçları canlandırır, bridge ölçümü dışarı, komutu içeri taşır.

**Onur, derin**

- Kafka servisler arasındaki posta kutusudur. Dört kutu (topic) var: ham ölçüm, gösterge, komut, uygulanan komut. Servisler birbirini tanımaz, yalnız kutuyu bilir.
- Spark ham ölçümü özetler, ClickHouse saklar, Grafana gösterir.

**Onur'un kısmı, diğeri için temel:** Onur'un tarafı verinin yolu: Kafka taşır, Spark özetler, ClickHouse saklar, Grafana gösterir.

**Şuraya bak**

- (A) `services/sumo_bridge/bridge.py`, ara: `"queue": q_main + q_side`. Kafka'ya giden mesajın içi. Ana yol ve yan yol kuyruğu ayrı tutuluyor, çünkü hangi plana geçileceğine bu ikisi karar verdiriyor.
- (A) `services/decision/decision.py`, ara: `producer.produce(E["TOPIC_COMMANDS"]`. Kararın komuta dönüştüğü satır. Karar servisi SUMO'ya dokunmaz, yalnız kutuya mesaj bırakır.
- (O) `.env.example`, ara: `TOPIC_RAW=traffic-raw`. Dört topic adı burada. Koda gömülmemiş olması ödev şartı.
- (O) `docker-compose.yml`, ara: `kafka-init:`. Topic'leri bir kez açıp kapanır. Docker'da "Exited (0)" görmeniz hata değil.

**Dene:** Koşu sürerken tarayıcıda localhost:8123/play adresini açın (kullanıcı ve şifre: traffic). Son pencereleri isteyin ve aynı sayıyı Grafana'da bulun.

```sql
SELECT tls_id, window_end, avg_queue, active_program FROM traffic.tls_metrics FINAL ORDER BY window_end DESC LIMIT 9
```

**Sorular**

- Kafka'yı çıkarıp servisleri doğrudan bağlasak ne kaybederiz?
  - Cevap: Servisler birbirine bağımlı olur; biri durunca diğeri de etkilenir. Kafka mesajı bir süre saklar ve yeni bir dinleyici eklemek diğerlerini değiştirmez.
- Bir ölçümün SUMO'dan çıkıp plan değiştirmesine kadar geçtiği durakları say.
  - Cevap: bridge, traffic-raw, Spark, tls-metrics, karar servisi, signal-commands, yine bridge, SUMO.

## 18 Aralık Cuma: Harita nasıl simülasyona dönüşüyor, servis neyi hatırlıyor?

Bugün Claude haritayı SUMO ağına çevirir, kavşak kimliklerini eşler ve karar servisindeki hatırlama hatasını düzeltir. Kavşakları netedit'te gözle kontrol etmek size düşer.

**Ali, derin**

- OpenStreetMap'te tek bir kavşak birkaç ayrı noktadan oluşur. netconvert yakın noktaları birleştirir ve haritadaki ışık işaretlerini kavşağa bağlar.
- Sinyal planı fazlardan oluşur. Her fazın state yazısında her harf bir geçiştir: G öncelikli yeşil, g yol vererek yeşil, y sarı, r kırmızı.

**Ali'nin kısmı, diğeri için temel:** Ali gerçek haritayı simülasyon ağına çeviriyor ve her kavşak için üç plan üretiyor: normal, ana yol öncelikli, yan yol öncelikli.

**Onur, derin**

- Karar servisi her koşu ve kavşak için bir durum tutar: düzey, üst üste kaç yüksek pencere geldi, son değişiklik ne zamandı, hangi plan çalışıyor.
- Aynı RUN_ID yeniden koşunca simülasyon saati sıfırlanır ama durum eski kalır. Çözüm: saat geriye giderse durumu sıfırla.

**Onur'un kısmı, diğeri için temel:** Onur, bir deneyin öncekinden etkilenmediğini sağlıyor. Yoksa sonuçlara güvenilmez.

**Şuraya bak**

- (A) `sumo/build_net_from_osm.sh`, ara: `--junctions.join`. Yakın noktaları tek kavşak yapar. Olmasaydı bir kavşak yerine birkaç ayrı ışık görürdük.
- (A) `scripts/gen_tls_programs.py`, ara: `def main_score`. Hangi fazın ana yola yeşil verdiğini sayarak bulur. config'teki main_edges yanlışsa burada yanlış faz seçilir.
- (O) `services/decision/decision.py`, ara: `class TlsState`. Servisin hafızası. Bugünkü düzeltme bu hafızanın ne zaman silineceğiyle ilgili.
- (O) `services/decision/decision.py`, ara: `interval_ok = `. Son değişiklikten bu yana geçen süre. Eski koşudan 3000 kalmışsa ve yeni koşu 100'deyse sonuç eksi çıkar.

**Dene:** Üretilen plan dosyasında normal ve main_priority planlarını yan yana bulun. Fazların sürelerini toplayın: ikisi de aynı çevrimi vermeli. Öncelik yeşil ekleyerek değil, kaydırarak sağlanıyor.

**Sorular**

- Öncelikli planda çevrim süresi neden uzamıyor?
  - Cevap: Eklenen saniye diğer yönden alınıyor. Çevrim üç kavşakta aynı kaldığı için aralarındaki zamanlama ilişkisi bozulmuyor.
- Düzeltme olmadan aynı RUN_ID ile tekrar koşsak sonuçta ne görürdük?
  - Cevap: Adaptif koşu uzun süre komut göndermez, sabit plana benzerdi. Biz de "adaptif işe yaramıyor" diye yanlış sonuç çıkarabilirdik.

## 19 Aralık Cumartesi: Trafiği kim üretiyor, gecikmeyi nasıl ölçüyoruz?

Bugün Claude dört senaryonun yollarını yeni ağa taşır ve sistem ölçümü scriptini yazar. Senaryonun gerçekçi görünüp görünmediğine sumo-gui'de siz karar verirsiniz.

**Ali, derin**

- Araçlar sentetik. exp(0.17), saniyede ortalama 0,17 aracın rastgele aralıklarla gelmesi demek; saatte yaklaşık 612 araç.
- surge senaryosu normal talebin üstüne 1200 ile 2400. saniyeler arasında ek akış koyar. lane_closure talebi değil yolu bozar: bir şeridi kapatır.

**Ali'nin kısmı, diğeri için temel:** Ali dört durum kuruyor: normal, ana yolda ani artış, yan yolda artış, şerit kapanması. Hepsi iki kontrol yöntemiyle de koşacak.

**Onur, derin**

- Gecikme, penceredeki son ölçümün üretilmesinden komutun uygulanmasına kadar geçen süre. Kuyruğun ilk oluştuğu andan başlamaz; bunu raporda açık yazın.
- p50 ortadaki değer. p95, ölçümlerin yüzde 95'inin altında kaldığı değer. Ortalama, arada bir yaşanan uzun gecikmeyi gizler.

**Onur'un kısmı, diğeri için temel:** Onur sistemin hızını ve kesintisizliğini ölçüyor: karar ne kadar geç geliyor, saniyede kaç kayıt işleniyor, veri hiç kopuyor mu.

**Şuraya bak**

- (A) `sumo/scenarios/surge.rou.xml`, ara: `surge_WE`. Ek akışın başlangıcı, bitişi ve yoğunluğu. Grafana'da kuyruğun yükseldiği anla karşılaştırın.
- (A) `services/sumo_bridge/bridge.py`, ara: `traci.lane.setDisallowed(ev["lane"], ["passenger"])`. Şerit kapanması: şeridi otomobile yasaklıyor. Yol silinmiyor.
- (O) `infra/clickhouse/init/01_schema.sql`, ara: `latency_ms`. Gecikme veritabanında hesaplanıyor: uygulama zamanı eksi kaynak ölçüm zamanı.
- (O) `services/spark/metrics_job.py`, ara: `withWatermark`. Geç gelen veri için bekleme sınırı. Sınır olmasa Spark eski pencereleri sonsuza kadar bellekte tutardı.

**Dene:** Bir adaptif koşudan sonra gecikmeyi kendiniz ölçün. Karar süresi ile toplam süre arasındaki fark, komutun yola çıkıp uygulanma süresidir.

```sql
SELECT quantile(0.5)(latency_ms), quantile(0.95)(latency_ms), quantile(0.5)(decision_ms) FROM traffic.control_applied
```

**Sorular**

- Gerçek sayım verisi yok. Bu bir sorun mu?
  - Cevap: Belge bunu zorunlu tutmuyor; kontrollü ve tekrarlanabilir sentetik talep yeterli. Ama sonucu gerçek İzmit trafiğine genelleyemeyiz.
- Ortalama gecikme iyi, p95 kötüyse ne anlarız?
  - Cevap: Çoğu karar hızlı, ama arada bir belirgin geciken kararlar var. Nedenini o anlardaki Spark paketlerinde ararız.

## 20 Aralık Pazar: Karar mantığı: projenin kalbi

Bugün Claude ölçüm ve grafik işlerini yapar. Webster payını hesaplayan parçayı Ali kendi yazar, Claude yalnız inceler. Sunumda en çok soru buradan gelir, ikiniz de bu günü atlamayın.

**Ali, derin**

- Düzey iki eşikle belirlenir. Test ağında yükseğe 9'da girilir, ancak 6'nın altına inince çıkılır. Buna histerezis denir.
- Plan değişmesi için üç koşul gerekir: hedef plan farklı olmalı, yüksek düzey üst üste 3 pencere sürmeli, son değişiklikten 90 simülasyon saniyesi geçmeli.

**Ali'nin kısmı, diğeri için temel:** Ali kararın kuralını yazıyor: kuyruk üç pencere boyunca yüksekse, hangi yön daha doluysa ona yeşil kaydır.

**Onur, derin**

- Hata çubuğu üç tohum arasındaki yayılmadır. Çubuk uzunsa sonuç tohuma göre çok değişiyor demektir.
- Koşu bittiğinde hâlâ yolda olan araçlar tabloya girmezse en çok sıkışan araçlar kaybolur ve sonuç olduğundan iyi görünür.

**Onur'un kısmı, diğeri için temel:** Onur karşılaştırmanın dürüst olmasını sağlıyor: yolda kalan araçları ayrı sayıyor, sonuçların ne kadar oynadığını gösteriyor.

**Şuraya bak**

- (A) `services/decision/decision.py`, ara: `def level_of`. Histerezis burada. prev önceki düzeydir; aynı kuyruk değeri, nereden geldiğine göre farklı düzey verebilir.
- (A) `services/decision/decision.py`, ara: `return PROG["main_priority"] if`. Yön seçimi: ana yol kuyruğu yan yoldan büyük ya da eşitse ana yola öncelik.
- (O) `scripts/analyze.py`, ara: `yerr=std`. Hata çubuklarının çizildiği yer: ortalamanın üstünde ve altında bir standart sapma.
- (O) `scripts/calibrate_thresholds.py`, ara: `high_enter = max(1, round(p95))`. Yüksek eşik, normal trafiğin p95 değerinden geliyor. Elle seçilmedi.

**Dene:** Kâğıtta yapın. Eşikler orta 7/5, yüksek 9/6; başlangıç düşük. Kuyruk sırayla 8, 10, 7, 9, 5 olsun. Her adımda düzeyi ve üst üste yüksek sayısını yazın. Cevap: orta, yüksek 1, yüksek 2, yüksek 3 (plan değişebilir), orta.

**Sorular**

- Kuyruk 7. Düzey nedir?
  - Cevap: Tek başına bilinemez. Önceki düzey yüksekse yüksek kalır, düşükse orta olur. Histerezisin anlamı bu.
- Yüksek başladıktan sonra plan en erken ne zaman değişir?
  - Cevap: Üçüncü pencere gerekir. Pencereler 6 gerçek saniyede, yani 30 simülasyon saniyesinde bir kayıyor; ilk yüksek pencereden yaklaşık 60 simülasyon saniyesi sonra.
- Sabit plan neden Webster payıyla kuruldu?
  - Cevap: Adaptifi zayıf bir rakiple karşılaştırmamak için. Eşit yeşil, talebi eşit olmayan bir kavşakta kötü bir plandır.

## 21 Aralık Pazartesi: Adil deney ve mimari çizimi

Bugün Claude deneyi gece boyunca koşturur ve rapor iskeletini çıkarır. Mimari diyagramı Onur kendi çizer, belge bunu ekipten istiyor.

**Ali, derin**

- 24 koşu = 4 senaryo × 2 kontrol yöntemi × 3 tohum. Aynı tohum iki yöntemde de aynı araç gelişlerini hedefler.
- İki yöntem de normal planla başlar. Sabit koşuda ölçüm ve düzey hesabı yine yapılır, yalnız komut gönderilmez.

**Ali'nin kısmı, diğeri için temel:** Ali deneyi adil kuruyor: ağ, talep, süre ve tohum aynı, tek fark plan değiştirme izni.

**Onur, derin**

- Spark aynı pencereyi veri geldikçe birkaç kez yazar. ClickHouse'taki tablo türü en son yazılanı tutar; sorgudaki FINAL bunun için var.
- Diyagramda kutular servisleri, oklar topic'leri göstermeli. Ok üstüne topic adını yazın.

**Onur'un kısmı, diğeri için temel:** Onur verinin saklanmasını ve mimarinin çizimini üstleniyor. Analiz ile karar iki ayrı kutu olmalı.

**Şuraya bak**

- (A) `scripts/run_experiments.py`, ara: `itertools.product`. 24 birleşimi üreten satır.
- (A) `services/decision/decision.py`, ara: `if m["mode"] != "adaptive"`. Sabit koşu burada durur. Deneydeki tek fark bu satır.
- (O) `infra/clickhouse/init/01_schema.sql`, ara: `ReplacingMergeTree(inserted_at)`. Aynı pencerenin eski hâlini yenisiyle değiştiren tablo türü.
- (O) `services/spark/metrics_job.py`, ara: `outputMode("update")`. Pencere kapanmadan ara sonuç gönderilmesini sağlar. Karar servisi bu yüzden pencerenin tamamlanmasını ayrıca bekliyor.

**Dene:** results klasöründe bir sabit ve bir adaptif koşunun meta.json dosyasını açıp karşılaştırın. mode, run_id ve zaman dışında fark bulursanız deney adil değildir.

**Sorular**

- Neden gece boyunca, neden 5 kat hızda?
  - Cevap: Koşu 3600 simülasyon saniyesi, 5 kat hızda 12 dakika. 24 koşu yaklaşık 4 saat 50 dakika eder. Daha hızlıda Spark pencereleri daha az ölçümle karar verirdi.
- Sonucu görüp eşiği değiştirsek ne olur?
  - Cevap: Eşiği sonuca uydurmuş oluruz. Parametreleri bu yüzden deneyden önce donduruyoruz.

## 22 Aralık Salı: Sayıları okumak ve söylemek

Bugün Claude tabloları ve grafikleri üretir. Her sayının ne anlama geldiğini cümleye siz çevirirsiniz.

**Ali, derin**

- İyileşme yüzdesi: sabit eksi adaptif, bölü sabit. Örnek: bekleme 40 saniyeden 34'e inerse yüzde 15 iyileşme. Hız ve throughput'ta işaret tersine döner.
- Bekleme azalıp duruş sayısı artabilir. Tek metrikle "daha iyi" demeyin.

**Ali'nin kısmı, diğeri için temel:** Ali trafik sonucunu anlatıyor: araçlar daha az mı bekledi, hangi senaryoda ve yüzde kaç?

**Onur, derin**

- Üç sistem sayısı: uçtan uca gecikme, saniyede işlenen kayıt, veri sürekliliği. 5 kat hızda üç kavşaktan saniyede yaklaşık 15 ham kayıt beklenir.
- Gecikmeyi simülasyon süresine çevirin: 3 gerçek saniye, 5 kat hızda 15 simülasyon saniyesidir.

**Onur'un kısmı, diğeri için temel:** Onur sistem sonucunu anlatıyor: karar kaç saniyede uygulandı, veri hiç koptu mu?

**Şuraya bak**

- (A) `scripts/analyze.py`, ara: `LOWER_BETTER = `. Düşük olması iyi olan metrikler. Listede olmayanlarda işaret ters hesaplanıyor.
- (A) `scripts/analyze.py`, ara: `imp = (fv - av)`. İyileşme yüzdesinin formülü. Pozitifse adaptif daha iyi.
- (O) `services/sumo_bridge/bridge.py`, ara: `step_wall = step_len / SPEEDUP`. Hızlandırma burada. Gerçek ve simülasyon saniyesi arasındaki 5 kat fark buradan geliyor.
- (O) `services/spark/metrics_job.py`, ara: `F.count(F.lit(1)).alias("n_records")`. Penceredeki kayıt sayısı. Beklenenden düşükse veri kopmuş olabilir.

**Dene:** comparison.csv'den bir satır seçip yüzdeyi hesap makinesiyle bulun. Sonra sonucu tek cümleyle söyleyin: hangi senaryo, hangi metrik, kaçtan kaça, yüzde kaç.

**Sorular**

- Ortalama yüzde 4 iyi ama hata çubukları örtüşüyor. Ne dersin?
  - Cevap: Bu deneyde belirgin bir fark göremedik. Üç koşu böyle küçük bir farkı kesin göstermeye yetmez.
- Trafik metriklerini neden Spark'tan değil SUMO çıktısından alıyoruz?
  - Cevap: SUMO her aracın tüm yolculuğunu bilir. Spark kavşaktaki anlık ölçümü özetler; onun işi karar için hızlı gösterge üretmek.

## 23 Aralık Çarşamba: Neden kaybettik, sistem neyi yapamaz?

Bugün Claude temiz kurulumdaki hataları bulur ve README'yi düzeltir. Tartışma bölümündeki nedenleri siz kurarsınız, çünkü hocanın soracağı yer orası.

**Ali, derin**

- Adaptif geç tepki verir: pencerenin dolması, üç pencere şartı ve gecikme birikir. Kısa süren bir yoğunluk bitmiş olabilir.
- Ana yola verilen yeşil yan yoldan alınır. Toplam iyileşirken yan yol kötüleşebilir.

**Ali'nin kısmı, diğeri için temel:** Ali kontrolün sınırını anlatıyor: geç tepki verir ve bir yöne verdiğini diğerinden alır.

**Onur, derin**

- Compose sırayla başlatır: Kafka sağlıklı olmadan topic açılmaz, topic açılmadan Spark başlamaz.
- Tek Kafka düğümü ve tek Spark makinesi var. Prototip için yeterli, ama biri çökerse sistem durur.

**Onur'un kısmı, diğeri için temel:** Onur kurulumun her bilgisayarda aynı çalışmasını sağlıyor. Sınır: her şey tek makinede.

**Şuraya bak**

- (A) `config/config.yaml`, ara: `n_consecutive: 3`. Tepki hızıyla kararlılık arasındaki ayar. Küçük olsa daha hızlı ama daha titrek olurdu.
- (A) `config/config.yaml`, ara: `medium: keep`. Orta düzeyde planı koruma kararı. "normal" olsaydı plan gidip geliyordu, testte görüldü.
- (O) `docker-compose.yml`, ara: `condition: service_healthy`. Yalnız açılmış olmasını değil, hazır olmasını bekler.
- (O) `docker-compose.yml`, ara: `mem_limit: 1536m`. Bellek sınırı. 16 GB'lık dizüstünde çalışsın diye konmuş.

**Dene:** Adaptifin en zayıf olduğu senaryoyu bulun. Grafana'da plan zaman çizelgesine bakın: plan hiç mi değişmedi, geç mi değişti, çok mu sık değişti? Üçü farklı neden demektir.

**Sorular**

- Adaptif neden her zaman kazanmaz?
  - Cevap: Talep dengeli ve sabitse iyi ayarlı sabit plan zaten uygundur. Adaptif ancak talep değiştiğinde fark yaratır, o da geç tepki verir.
- Beş kavşağa çıkarsak ne değişir?
  - Cevap: Kod aynı kalır; ağ, tls eşlemesi ve main_edges değişir. Ama her kavşak tek başına karar verdiği için komşuların birbirini etkilemesi daha önemli hâle gelir.

## 24 Aralık Perşembe: Çapraz prova: diğerinin kısmını sen anlat

Bugün Claude hoca rolüne geçer: soru sorar, cevabınızdaki boşluğu söyler. Yeni kod yazmaz.

**Ali, derin**

- Veri hattını sen anlat: ölçüm hangi kutulardan geçti, Spark neyi özetledi, gecikme kaç saniye çıktı.
- Her sayının yanında nereden geldiğini söyle: hangi dosya, hangi tablo.

**Ali'nin kısmı, diğeri için temel:** Bugün kontrol mantığını sen anlatıyorsun: düzey, histerezis, üç pencere, 90 saniye.

**Onur, derin**

- Karar mantığını sen anlat: düzey nasıl bulunur, plan ne zaman değişir, sabit plan neden Webster payıyla kuruldu.
- Bilmediğin soruda "bunu ölçmedik" demek, uydurmaktan iyidir.

**Onur'un kısmı, diğeri için temel:** Bugün veri hattını sen anlatıyorsun: dört topic, pencere, gecikme.

**Şuraya bak**

- (A) `config/config.yaml`, ara: `thresholds:`. Sunumda açık dursun. Eşik sorusu gelince göstereceğiniz yer.
- (O) `README.md`, ara: `## Mimari`. Bir dakikalık anlatımın haritası. Okları sırayla takip edin.

**Dene:** Telefonu kaydedip ikişer dakika anlatın: önce diğerinin kısmı, sonra kendi kısmınız. Kaydı dinleyip takıldığınız üç yeri yazın.

**Sorular**

- Gecikmenin en büyük parçası ne?
  - Cevap: Kendi ölçümünüzle cevap verin: veri→karar süresi ile karar→uygulama süresini karşılaştırın. Ölçmediyseniz tahmin söylemeyin.
- Karar neden Spark içinde verilmiyor?
  - Cevap: Belge istiyor. Ayrıca kuralı değiştirmek için veri işleme işini yeniden başlatmak gerekmiyor ve karar mantığı ayrı test edilebiliyor.
- Bu kodun bu satırı ne yapıyor?
  - Cevap: Claude'a depodan rastgele bir satır seçtirin ve bu soruyu sordurun. Üç satır Ali'nin, üç satır Onur'un alanından olsun.

## 25 Aralık Cuma: Demo hazırlığı

Teslim bittiyse Claude ile demo akışını çalışın. Sunum 28 Aralık ile 8 Ocak arasında.

**Ali, derin**

- Demoda surge senaryosu göster: 1200. saniyeden sonra kuyruk büyür, ardından plan değişir. 5 kat hızda yoğunluk 4. dakikada başlar.

**Ali'nin kısmı, diğeri için temel:** Ali simülasyonu başlatır ve yoğunluğun ne zaman geleceğini söyler.

**Onur, derin**

- Grafana'da sırayla kuyruk, plan zaman çizelgesi ve gecikme panelini göster. Docker açılmazsa diye videoyu hazır tut.

**Onur'un kısmı, diğeri için temel:** Onur ekranda kuyruğu ve plan değişimini gösterir.

**Dene:** Demoyu baştan sona bir kez, internet kapalıyken deneyin. Docker imajları önceden indirilmiş olmalı.

**Sorular**

- Demo çalışmazsa ne yaparız?
  - Cevap: Önceden kaydedilen videoyu açar, aynı anlatıma devam ederiz.
