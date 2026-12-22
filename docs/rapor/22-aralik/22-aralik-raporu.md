# 22 Aralık — Ana deney sonuçları

## Deney ve kontrol

İzmit GMK Bulvarı’ndaki üç kavşak dört senaryoda karşılaştırıldı. Her senaryo sabit ve adaptif modda aynı üç tohumla 3.600 simülasyon saniyesi çalıştırıldı. Böylece 24 koşu elde edildi. İki mod da 90 saniyelik aynı normal planla başladı.

Köprü, dur çizgisinden en çok 150 m geriye kadar ve daha yakın bir sinyal varsa o sinyale kadar duran araçları saydı. Spark 24 saniyelik pencereyi her 6 saniyede güncelledi. Karar servisi orta yoğunluk için 6/4, yüksek yoğunluk için 11/8 giriş/çıkış eşiklerini kullandı. Ayrı giriş ve çıkış eşikleri, sayım eşik çevresinde oynadığında sık geçişi önler. Yüksek yoğunlukta öncelik değişimi üç ardışık pencere ve önceki değişimden itibaren en az 90 simülasyon saniyesi gerektirir. Planlar yeşil paylaşımını değiştirirken çevrimi 90 saniyede tutar.

## Trafik sonucu

| Senaryo | Sabit bekleme (sn) | Adaptif bekleme (sn) | Bekleme değişimi | Tamamlanan toplam, sabit → adaptif | Bitmeyen toplam, sabit → adaptif |
|---|---:|---:|---:|---:|---:|
| Normal | 25,48 | 47,60 | +%86,8 | 6.303 → 6.212 | 235 → 326 |
| Ana yol yoğunluğu | 74,55 | 247,12 | +%231,5 | 7.052 → 5.384 | 341 → 1.346 |
| Yan yol yoğunluğu | 33,18 | 33,70 | +%1,6 | 7.179 → 7.098 | 304 → 385 |
| Şerit kapanması | 30,58 | 31,34 | +%2,5 | 6.238 → 6.254 | 300 → 284 |

Bekleme değerleri üç koşunun ortalamasıdır. Her koşuda SUMO tripinfo kaydındaki tamamlanan yolculuklar ve süre sonuna kadar biriken bitmemiş yolculuk ölçümleri birlikte kullanıldı. Simülasyona henüz girmemiş araçlar bu sayımlara dahil değildir. Önceki tamamlanan araç odaklı özette ana yol yoğunluğunun etkisi daha küçük görünüyordu. Buradaki yüzde değişim (adaptif − sabit) / sabit × 100 formülüyle hesaplandı. CSV’deki iyileşme sütunu düşük değerin iyi olduğu metriklerde ters işaret kullanır.

Adaptif kontrolün bekleme ortalaması dört senaryoda da arttı. En büyük fark ana yol yoğunluğunda görüldü; tamamlanan araç sayısı da %23,7 düştü. Şerit kapanmasında ise bitmeyen araç sayısı %5,3 azaldı. Üç tohum betimsel karşılaştırma sağlar. Grafiklerde hata çubukları tohumlar arası standart sapmayı gösterir.

## Sistem ölçümü

Adaptif koşular 5× hızda, bir bölümü ikişerli ortak altyapıda çalıştırıldı. Gecikme (p50/p95), işlenen metrik satırı/saniye ve pencere boşlukları koşu bazında değerlendirilir. Satır/saniye ve pencere kayması betikte simülasyon zamanına göre hesaplanır. Farklı eşzamanlı yükler tek bir sistem performansı değeri olarak yorumlanmaz.

[Tüm metrikler](comparison.csv) · [Koşu tablosu](summary_runs.csv)

12 ana adaptif koşuda 137 uygulanmış komut bulundu. Koşu bazında uçtan uca p50 2.617–3.020 ms, p95 2.821–3.282 ms ve işleme hızı 0,52 metrik satırı/simülasyon saniyesiydi. Üç kavşak × 12 koşunun 36 zaman dizisinde betiğin ölçütüne göre pencere boşluğu yoktu. [Koşu bazında sistem ölçümleri](sistem-metrikleri-ana-deney.txt)

[Bekleme grafiği](fig_waiting_time.png) · [Seyahat](fig_travel_time.png) · [Zaman kaybı](fig_time_loss.png) · [Duruş](fig_stops.png) · [Araç cinsinden kuyruk](fig_queue_veh_mean.png) · [Metre cinsinden kuyruk](fig_queue_len_m_mean.png)
