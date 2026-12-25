# Surge · yön değiştirme deneyi

Güvenli faz sürümüne, ana ve yan öncelik arasında geçiş için en az 2 ortalama araç farkı ve 2 ardışık değerlendirilen pencere şartı eklendi. Aynı üç surge tohumu, 3.600 simülasyon saniyesi ve 5× hızla çalıştırıldı. Yoğunluk eşikleri, trafik talebi ve güvenli faz geçişi korundu.

| Ölçüm | Sabit referans | İlk adaptif | Güvenli faz | Yön kuralı |
|---|---:|---:|---:|---:|
| Ortalama bekleme | 74,55 sn | 247,12 sn | 184,69 sn | 154,09 sn |
| Bitmeyen yolculuk, toplam | 341 | 1.346 | 1.234 | 1.113 |
| Doğrudan ana ↔ yan yön geçişi, toplam | 0 | 24 | 30 | 20 |
| Tamamlanan yolculuk, toplam | 7.052 | 5.384 | 6.026 | 6.264 |

Önceki koşularda sonuçlar tohuma göre belirgin değişti. Bu nedenle aynı tohumları ayrı bir Docker ortamında yeniden koşturduk ve farkın nasıl oluştuğunu plan geçişi kayıtları üzerinden araştırdık. Yeni koşularda SUMO imajı korundu; Kafka, Spark ve ClickHouse ayrı bir Compose projesinde çalıştı. Gerçek zaman pencerelerinin başlangıç konumu ve eşzamanlı yük de etkili olabildiği için gözlenen farkı yalnızca yön kuralına atfetmiyoruz. Tohum 3’te K3 normal plandan önceki güvenli koşuda yan yönle, yeni koşuda ana yönle çıktı. İlk çıkış yeni kuralın kapsamı dışındadır.

Yön geçişi, aynı kavşakta uygulandığı kaydedilen iki öncelik planı arasındaki doğrudan değişimdir. Normal plana giriş ve çıkışlar bu sayıya dahil değildir.

![Tohum ve sürüme göre ortalama bekleme](yon-waiting_time.svg)

- [Sunum ve teslim raporu](sunum-teslim-raporu.pdf)
- [Etkileşimli proje çalışma rehberi](proje-calisma.html)
- [Eşleştirilmiş koşu sonuçları](yon-histerezisi-sonuclari.csv)
- [Bitmeyen yolculuk grafiği](yon-unfinished.svg)
- [Doğrudan yön geçişi grafiği](yon-reversals.svg)
