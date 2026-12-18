---
name: gun-basla
description: Trafik projesinde güne başla. Depoyu güncelle, diğer kişinin son durumunu ve bugünün görevlerini çıkar. Kullanıcı "bugün ne yapıyoruz", "güne başla" ya da "nerede kaldık" dediğinde kullan.
---

1. `git status -sb` çalıştır. Kaydedilmemiş değişiklik varsa dur ve sor. Yoksa `git switch main` ve `git pull --ff-only`.
2. `git config user.name` ile kullanıcının A mı O mu olduğunu bul.
3. `.claude/gunluk-a.md` ve `.claude/gunluk-o.md` içinde en üstteki günü oku. Diğer kişinin bir beklentisi varsa en başa yaz.
4. `docs/TESLIM-PLANI.md` içinde bugünün bölümünü ve önceki günlerden işaretlenmemiş görevleri oku.
5. `gh pr list` ile kullanıcının incelemesini bekleyen PR'lara bak. `gh` yoksa GitHub sayfasına bakmasını söyle.
6. En fazla 10 satırla söyle: geride kalan iş, bugünün görevleri, inceleme bekleyen PR, gün bitti ölçütü.
7. Diğer kişinin son ders notunu (`docs/ogrenme/`) iki cümleyle özetle ve ondan bir soru sor. Ardından `docs/OGRENME-REHBERI.md` içinde bugünün konusunu söyle.
8. İlk görev için dal adı öner ve başlamak için onay iste.
