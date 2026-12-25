# Araç uyarmalı kontrol

Karar servisi yoğunluk düzeyine göre yeşilin alt ve üst sınırlarını seçer; ışık bu sınırlar içinde araca göre uzar. İlk 24 koşu ve parametreleri korunur, bu sonuçlar ayrı bir ektir.

- Gerçek hat, surge tohum 1: bekleme 97,43 → 83,29 sn, biten 2265 → 2295.
- Benzetim, Normal, tohum 4–13: bekleme 24,1 → 11,4 sn, 10/10 tohumda düştü.
- Benzetim, Ana yol yoğunluğu, tohum 4–13: bekleme 78,0 → 52,1 sn, 7/10 tohumda düştü.
- Benzetim, Yan yol yoğunluğu, tohum 4–13: bekleme 35,1 → 12,2 sn, 10/10 tohumda düştü.
- Benzetim, Şerit kapanması, tohum 4–13: bekleme 23,6 → 11,3 sn, 10/10 tohumda düştü.

Bu ek hazırlanırken gerçek hatta tek koşu vardı; 12 koşunun sonucu [final raporundadır](../final/README.md). Benzetim Kafka ve Spark'ı çalıştırmaz ve tohum 1'de gerçek hattan iyimser çıktı (60,88 / 83,29 sn). Kural, parametre dondurmasından sonra eklendi. Diğer sınırlar PDF Ek D'de.

[Teslim raporu](sunum-teslim-raporu.pdf) · [Çalışma rehberi](proje-calisma.html) · [Benzetim CSV'si](benzetim-sonuclari.csv) · [Gerçek koşu CSV'si](gercek-kosu.csv)
