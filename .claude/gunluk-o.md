# Günlük O
Yalnız O yazar. En yeni gün üstte, gün başına en fazla 6 satır.

## 22 Aralık
- Bitti: 24 koşu comparison.csv'sini bağımsız doğruladım (44/44 uyuştu); sistem metriklerini senaryo tablosuna döküp rapora ekledim; adaptifin kaybetme nedenini araştırdım.
- Doğrulama: `docker compose config -q` boş; kendi hesabım comparison.csv ile 1e-6 toleransta aynı; 24 koşu tam.
- Tanı: adaptif kararsız (tohumlar arası çok oynak). Sebep — yön seçiminde histerezis yok (`decision.py:target_program`) + `medium=keep` dengeli plana dönüşü kilitliyor. Bug değil, politika zayıflığı. Parametreler donuk, değiştirmedim.
- A'dan beklediğim: tanıyı rapora "Tartışma/Kısıtlar" olarak koyalım mı; istersek decisions tablosundan geçiş sayısıyla kanıtlarım.
- Öğrendiğim: başkasının koşturduğu çıktıyı ham veriden yeniden hesaplayıp doğrulayabiliyorum; yüksek varyans tek başına istikrarsız kontrolün işareti.

## 21 Aralık
- Bitti: rapor için mimari + veri akışı diyagramı (`docs/rapor/mimari-veri-akisi.svg` + `mimari.md`); PR #6'nın merge çakışmasını çözüp push'ladım.
- Doğrulama: `docker compose config -q` boş (yalnız belge değişti); #6 artık GitHub'da MERGEABLE/CLEAN; diyagram render'ı gözle temiz, içerik compose/.env/şema ile doğrulandı.
- Yarım kaldı: rapor görevi 2 (harita/veri/kütüphaneler) ve 3 (Grafana ekran görüntüleri — gece 24 koşu çalışınca).
- A'dan beklediğim: #6'yı incele ve birleştir (çakışma çözüldü). Not: #11 zaten analyze-kuyruk içinde, #6 merge olunca gelir.
- Öğrendiğim: merge çakışması koddan değil komşu satır değişikliğinden de çıkabilir; `git merge-tree` ile push'tan önce çakışmayı görebiliyorum.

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
