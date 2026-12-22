# Ortak devir dosyası (en fazla 500 kelime, üzerine yaz)

Güncelleme: 22 Aralık 2026.

**Hedef:** GMK Bulvarı'ndaki üç sinyalli kavşakta sabit ve adaptif kontrolü karşılaştır. Bitiş ölçütü: 24 koşu, ölçülmüş rapor, depo hocaya açık.

## Bugünkü durum
- Dört sabit kalibrasyon tamamlandı: `webster_cal_20261220_181804_{normal,surge}_fixed_seed{1,2}`, K1–K3 3600 sn, hız 5×. Öneri ve config: medium 6/4, high 11/8. Surge dönemi (1200–2400) toplu medyanı 8.4, high_enter 11'in altında; uyarı config'te korunuyor.
- Sekiz deneme tamamlandı, hepsi 3600 sn/tohum 1: `trial_20261220_{normal,surge}_{fixed,adaptive}_seed1`, `trial_20261220b_{side_surge,lane_closure}_{fixed,adaptive}_seed1`. İlk `side_surge_fixed` denemesi Docker bağlantısı kesilince 2776'da yarıda kaldı; onu sayma. Aynı koşul `20261220b` kimliğiyle baştan sona yeniden ölçüldü.
- Özet CSV: `results/trial_20261220_summary.csv`. Bitmiş yolculuk ortalamaları ve bitmemiş sayıları burada. Tüm 8 XML parse edildi. Adaptif plan değişimleri ClickHouse'a kaydedildi: normal K3, surge K1–K3, side_surge K2–K3, lane_closure K3.
- Tek tohum kullanıldı; sapma/hata çubuğu çıkarma ve 24 koşu gibi sunma. Surge koşusunda adaptif 545 bitmemiş, sabit 148; sonucu olduğu gibi raporla.

## Kararlar ve depo
- Dal `feature/kuyruk-olcumu`. Ali dosyaları `sumo/`, `services/sumo_bridge/`, `services/decision/`, `config/`. Onur dosyalarına dokunma. Açık GitHub PR araması boş döndü.
- `config/config.yaml`: eşikler 6/4 ve 11/8, surge uyarısı yorumda. Webster normal yeşilleri K1 58/20, K2 46/32, K3 64/20; çevrim 90 sn. Bridge `--tripinfo-output.write-unfinished` kullanıyor.
- Docker Desktop tekrar başlatıldı; Compose servisleri çalışıyor. Değişiklikler commit edilmedi; push/merge onaysız yok. `docker compose down -v` çalıştırma.

## Sonraki işler ve doğrulama
- 24 koşuluk ana deney planına geç; tek tohumlu bugünkü tabloyu ön sonuç olarak kullan. Rapor sayıları yalnız XML ölçümünden al.
- Onur'un `analyze.py` bitmemiş araç ayrımı ve grafikleri Türkçe birim/hata çubukları görevleri hâlâ açık; onun dosyalarına dokunma.
- 21 Aralık (O): PR #6 merge çakışması çözüldü, push'landı; artık GitHub'da MERGEABLE. Çakışma yalnız `docs/TESLIM-PLANI.md`'deydi, kodda değil. İncelemeyi/birleştirmeyi A yapmalı. Not: #11 zaten `analyze-kuyruk` dalının içinde, #6 merge olunca main'e gelir — #11 ayrıca merge gerekmeyebilir.
- 21 Aralık (O): rapor mimari + veri akışı diyagramı `docs/rapor/mimari-veri-akisi.svg` (+ `mimari.md`), PR #13 merge oldu.
- 22 Aralık (O): 24 koşu comparison.csv bağımsız doğrulandı (44/44 uyuştu, koşular tam); sistem metrikleri senaryo tablosu rapora eklendi (dal `olcum/sonuc-dogrulama`, PR açıldı).
- 22 Aralık (O) TANI — adaptif kaybediyor ve tohumlar arası çok oynak. Bug değil: (1) yön seçiminde histerezis yok (`decision.py:target_program`), geç tepkiyle ana↔yan salınır; (2) `medium=keep` öncelikli plandan normale dönüşü kuyruk <4 olana dek engeller, dengeli plana dönemez. Surge'de yanlış öncelikli planda sıkışabiliyor. Parametreler DONUK — düzeltme yok; rapora dürüst "Tartışma/Kısıtlar" olarak girmeli. İstenirse decisions tablosundaki geçiş sayısıyla kanıtlanır.
- Doğrulama: `docker compose config -q` (boş çıktı), sonra `docker compose up -d --build kafka clickhouse spark decision-service grafana`. Bugünkü 8 koşu Docker'dan çalıştı; yerel Python komutu Windows'ta kurulu değildi.
