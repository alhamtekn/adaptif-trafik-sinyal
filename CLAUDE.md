# Adaptif Trafik Sinyal Kontrol Sistemi
Mod: ders
Teslim: hedef 24 Aralık 2026 Perşembe, son sınır 25 Aralık Cuma 17.00. Sunumlar 28 Aralık - 8 Ocak.

Ortak durum: @.claude/handoff.md
Günlük plan ve görev işaretleri: docs/TESLIM-PLANI.md (yalnız bugünün bölümünü oku)
Öğrenme konuları: docs/OGRENME-REHBERI.md (yalnız bugünün bölümünü oku). Günlük ders notları: docs/ogrenme/

## Öğreterek çalış
- Kod yazmadan önce ne yapacağını ve nedenini en fazla 4 cümleyle anlat.
- Bitince hangi dosyada hangi metne bakılacağını ve o satırın anlamını göster.
- Kullanıcı kendi alanını derin, diğerininkini temel düzeyde bilmeli. İkisi de sunumda soru alacak.
- Kullanıcı anlatamıyorsa iş bitmiş sayılmaz.

## Kim çalışıyor?
`git config user.name` çıktısına bak: `alhamtekn` = A, `OnurTOPBAS` = O. Başka bir değer çıkarsa sor.
- A: simülasyon ve kontrol. sumo/, services/sumo_bridge/, services/decision/, config/
- O: veri hattı ve ölçüm. services/spark/, infra/, scripts/analyze.py, scripts/system_metrics.py
- İstisna: 18 Aralık'taki karar servisi sıfırlama hatası O'nun işi.
- Diğerinin dosyasına dokunman gerekiyorsa önce kullanıcıya söyle.

## Doğrulama
1. `docker compose config -q` (çıktı boş olmalı)
2. `docker compose up -d --build kafka clickhouse spark decision-service grafana`
3. `python scripts/run_experiments.py --scenarios surge --modes adaptive --seeds 1 --sim-end 1800` (yaklaşık 6 dk, HATA satırı olmamalı)

Yalnız belge değiştiyse 1. adım yeter. Çalıştırmadığın şeye "çalışıyor" deme, "doğrulanmadı" yaz.

## Git
- main'e doğrudan commit yok. Her iş ayrı dalda, PR ile. PR'ı diğer kişi inceler ve birleştirir.
- Herkes yalnız kendi yaptığı işi kendi hesabıyla commit'ler. Yazar adını ya da tarihi değiştirme, boş commit atma.
- Sayıyı artırmak için iş bölme; her commit tek başına anlamlı bir değişiklik olsun.
- Push, silme ve PR birleştirme öncesinde kullanıcıdan onay al.
- Mesaj biçimi: `alan: ne yapıldı`, kısa Türkçe.

## Kurallar
- Spark yalnız analiz yapar, kararı karar servisi verir. Ödev belgesi bu ayrımı istiyor.
- Ayarlar config/config.yaml ve .env içinde durur, koda gömülmez.
- 21 Aralık'ta parametreler donar. Sonra eşik, plan ya da talep değiştirilmez.
- Sonucu iyi göstermek için eşik ya da talep ayarlanmaz. Adaptif kaybederse raporda yazılır.
- README'ye isim ve öğrenci numarası yazılmaz.
- `docker compose down -v` deney verisini siler; açık onay olmadan çalıştırma.
- Plan hazır, yeniden planlama yapma. Plandaki "kendin yaz" işinde kodu yazma; ne yapması gerektiğini anlat, kullanıcının yazdığını incele.
- Rapor metnini kullanıcının kendi ölçümü ve cümlesiyle kur. Ölçülmemiş sayı yazma.
