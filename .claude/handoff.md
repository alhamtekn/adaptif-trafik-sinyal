# Ortak devir dosyası (en fazla 500 kelime, üzerine yaz)
Güncelleme: 17 Aralık 2026

**Hedef:** Gerçek konumdaki 3 sinyalli kavşakta sabit ve adaptif kontrolü karşılaştıran çalışır sistem ve rapor.
**Bitti ölçütü:** 24 koşunun tablosu, akademik rapor ve yalnız README ile başka bilgisayarda açılan sistem.

## Durum
- Kafka, Spark, karar servisi, ClickHouse, Grafana hattı geçici test ağında çalışıyor (PR notlarına göre; 17 Aralık'ta yeniden koşturulmadı).
- Eksik: gerçek konum ağı, 24 koşu, sistem metrikleri, rapor.

## Kararlar
- Pencere 24 sn, kayma 6 sn, hız 5 kat. Çevrim 18 gerçek saniye, pencere bundan uzun olmalı.
- Orta yoğunlukta mevcut plan korunur (`keep`); plan gidip gelmesin diye.
- Eşikler normal senaryonun p75 ve p95 değerinden çıkar.
- Konum (17 Aralık, A onayladı): İzmit, Gazi Mustafa Kemal Bulvarı (Kavaklar Cd., Adnan Menderes Blv., Yahyakaptan). OSM kutusu: kuzey 40.7695, güney 40.7655, batı 29.9535, doğu 29.9695. netconvert denemesinde birbirine bağlı 3 sinyalli kavşak verdi. Sinyal süreleri SUMO varsayılanı, netedit kontrolü yapılmadı.

## Bilinen tuzaklar
- Eski .env dosyalarında pencere 12/4 sn kalmış olabilir. Doğrusu 24/6.
- Aynı RUN_ID yeniden koşulursa karar servisi eski planı ve zamanı hatırlar, uzun süre komut göndermez. Düzeltilene kadar koşudan önce `docker compose restart decision-service`.
- Yan yeşil 20 sn altına inerse gen_tls_programs.py üç planı aynı üretir, adaptif hiçbir şey yapmaz.
- build_net_from_osm.sh ilk seferde plan üretme adımında hata verir, çünkü config eski kimlikleri taşır. Ağ dosyası yine de oluşur; config'i düzeltip gen_tls_programs.py'yi ayrıca çalıştır.
- Sabit planda ana ve yan yol eşit 42 sn. Düzeltilmeden yapılan karşılaştırma adaptifi haksız yere iyi gösterir.
- analyze.py kuyruk uzunluğunu hesaplamıyor ve bitmeyen araçları saymıyor.
