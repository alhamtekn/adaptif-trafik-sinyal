# Ortak devir dosyası (en fazla 500 kelime, üzerine yaz)
Güncelleme: 19 Aralık 2026

**Hedef:** Gerçek konumdaki 3 sinyalli kavşakta sabit ve adaptif kontrolü karşılaştıran çalışır sistem ve rapor.
**Bitti ölçütü:** 24 koşunun tablosu, akademik rapor ve yalnız README ile başka bilgisayarda açılan sistem.

## Durum
- Hat test ağında 19 Aralık'ta yeniden koşturuldu (surge adaptif): HATA yok, 3 kavşak da plan değiştirdi, 12 komut uygulandı.
- Reset hatası düzeltildi, inceleme bekliyor: PR #8 (`karar/kosu-sifirlama`). Birim testi eklendi.
- Sistem metrikleri eklendi, inceleme bekliyor: PR #9 (`olcum/sistem-metrikleri`, `scripts/system_metrics.py`).
- Eksik: gerçek konum ağı (A, PR #4/#5 incelenmeyi bekliyor), 24 koşu, rapor.

## Kararlar
- Pencere 24 sn, kayma 6 sn, hız 5 kat. Çevrim 18 gerçek saniye, pencere bundan uzun olmalı.
- Orta yoğunlukta mevcut plan korunur (`keep`); plan gidip gelmesin diye.
- Eşikler normal senaryonun p75 ve p95 değerinden çıkar.
- system_metrics.py'de "işlenen kayıt/sn" = pipeline çıktısı (tls_metrics satırı/sn). ClickHouse'a HTTP 8123 + urllib ile bağlanır; yerelde clickhouse_connect gerekmez.
- Konum (17 Aralık, A onayladı): İzmit, Gazi Mustafa Kemal Bulvarı (Kavaklar Cd., Adnan Menderes Blv., Yahyakaptan). OSM kutusu: kuzey 40.7695, güney 40.7655, batı 29.9535, doğu 29.9695. netconvert denemesinde birbirine bağlı 3 sinyalli kavşak verdi. Sinyal süreleri SUMO varsayılanı, netedit kontrolü yapılmadı.

## Bilinen tuzaklar
- Eski .env dosyalarında pencere 12/4 sn kalmış olabilir. Doğrusu 24/6.
- Aynı RUN_ID yeniden koşulursa karar servisi eski planı/zamanı hatırlıyordu; PR #8 ile düzeltildi (sim_time geriye gidince durum sıfırlanır). PR merge olunca koşu öncesi `docker compose restart decision-service` artık gerekmez.
- Yan yeşil 20 sn altına inerse gen_tls_programs.py üç planı aynı üretir, adaptif hiçbir şey yapmaz.
- build_net_from_osm.sh ilk seferde plan üretme adımında hata verir, çünkü config eski kimlikleri taşır. Ağ dosyası yine de oluşur; config'i düzeltip gen_tls_programs.py'yi ayrıca çalıştır.
- Sabit planda ana ve yan yol eşit 42 sn. Düzeltilmeden yapılan karşılaştırma adaptifi haksız yere iyi gösterir.
- analyze.py kuyruk uzunluğunu hesaplamıyor ve bitmeyen araçları saymıyor.
