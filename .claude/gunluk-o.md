# Günlük O
Yalnız O yazar. En yeni gün üstte, gün başına en fazla 6 satır.

## 19 Aralık
- Bitti: karar servisi reset düzeltmesi + test (PR #8); system_metrics.py gecikme p50/p95, kayıt/sn, veri boşluğu (PR #9).
- Doğrulama: `docker compose config -q` boş; test container'da 4/4; surge adaptif koşu HATA'sız, 12 komut; system_metrics gerçek koşuda 3 sayı bastı (p50=2604, p95=2805 ms, 0.54 satır/sn).
- Yarım kaldı: Ali'nin ağında 3 kavşaktan ClickHouse verisi doğrulaması — gerçek ağ (PR #4) merge olmadı.
- A'dan beklediğim: #4/#5'i hazırsa bildir; ben #8/#9'u inceleyecek birini bekliyorum (sen).
- Öğrendiğim: ortalama uzun gecikmeleri gizler, p95 kötü anı gösterir; boşluk eşiğini medyandan okumak koda sabit gömmekten iyi.

Şablon:

    ## GG Aralık
    - Bitti:
    - Doğrulama: komut ve sonuç
    - Yarım kaldı:
    - A'dan beklediğim:
    - Öğrendiğim:
