# Ajan talimatı: Düşük Işıklı Görüntü İyileştirme (YMH463 dönem projesi)

Bu dosya bilerek kısa tutuluyor. Projenin bütün kararları `kararlar.md`'de; bu dosyayla ya da başka bir talimat dosyasıyla çelişirse `kararlar.md` geçerlidir.

Bu repoda iki uygulayıcı ajan çalışıyor: Claude Code `main` dalında, Gemini `gemini/zero-dce` dalında ve ayrı bir çalışma klasöründe (git worktree). Kararları ve görev tanımlarını beyin (Yunus ve Claude) verir.

## Her göreve başlarken
1. Dalını kontrol et (`git branch --show-current`). Gemini isen dalın `gemini/zero-dce` olmalı; değilse dur ve bildir, yanlış klasörde olabilirsin. `main` dalında değilsen `git merge main` yap: `kararlar.md`'nin güncel hâli `main`'dedir, bu adımı atlarsan eski kararlarla çalışırsın.
2. `kararlar.md`'yi diskten, baştan sona oku.
3. Kolunu ve yazabileceğin yerleri K-06'dan, dalını K-07'den, ölçüm kısıtlarını K-08'den öğren. Kolunun dışındaki dosyalara dokunma.

## Dokunmayacağın dosyalar
`kararlar.md`, `AGENTS.md` ve `GEMINI.md` beyin dosyalarıdır; içeriklerini değiştirme. Önerin varsa görev sonu özetinde "Karar önerisi" başlığıyla yaz.

## Görev sonunda
K-41'deki özeti Türkçe ver.
