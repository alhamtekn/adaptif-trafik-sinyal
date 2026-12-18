---
name: gun-bitir
description: Trafik projesinde günü kapat. Doğrula, işaretle, devret, commit ve PR hazırla. Kullanıcı "günü bitir", "bugünlük bu kadar" ya da "devret" dediğinde kullan.
---

Bir adım başarısızsa dur ve çıktıyı göster.

1. **Kapsam:** `git status` ve `git diff --stat`. Bugünün göreviyle ilgisiz değişikliği söyle.
2. **Doğrula:** CLAUDE.md'deki Doğrulama komutlarını çalıştır, sonucu yaz.
3. **Gözden geçir:** Küçük diff'i oku; 30 satırdan büyükse `/code-review low` çalıştır.
4. **Öğret:** Bugünün gerçek diff'inden `docs/ogrenme/GG-a.md` ya da `GG-o.md` ders notunu yaz (GG gün, en fazla 30 satır):
   - Claude bugün ne yaptı, sade dille 3 cümle
   - Nereye bak: en fazla 4 gönderme. Dosya, aranacak metin, o satırın anlamı, silinirse ne olur
   - Diğer kişi için temel özet: 2 cümle
   - 3 soru ve cevapları
   Göndermedeki metnin dosyada geçtiğini grep ile doğrula. Sonra soruları kullanıcıya tek tek sor; cevap vermeden cevabı söyleme. Takıldığı parçayı açıklayıp yeniden sor.
5. **İşaretle:** `docs/TESLIM-PLANI.md` içinde yalnız gerçekten biten görevleri `[x]` yap.
6. **Devret:** Kullanıcının kendi günlük dosyasına bugünü ekle. Yeni karar ya da tuzak varsa `.claude/handoff.md` dosyasını güncelle. Diğer kişinin günlüğüne yazma.
7. **Commit:** İşaret ve günlük değişikliği ilgili işin commit'ine girsin; yalnız sayı artırmak için ayrı commit atma.
8. **Push ve PR:** Onay iste. Onay gelince push et, PR aç, diğer kişiyi inceleyici yap. Kendi PR'ını birleştirme.
