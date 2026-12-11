# Plan · 11 Kasım 2026 – 7 Şubat 2027 (13 hafta)

Hedef: takipçi az, o yüzden ilk iş **takipçi olmayanlara ulaşmak** (Reels sekmesi, Keşfet,
öneriler). Kurallar `voice.md`, tarihli liste `calendar.json` (finder'daki Takvim ve Feed
sekmeleri buradan okur). Saat her gün **19:00 Europe/Paris**. Reklam yok (voice.md).

## Güncel takvim kuralı (Yiğit, 5 ve 11 Aralık 2026)

- **Takvimin aslı claude.ai'deki "Paylaşım takvimi" sayfası:** https://claude.ai/artifact/UBkdHBYk1Cd4Gp2vHtTjnR
  Yiğit orada sürükleyip bırakır, sıraya ve yedeğe alır, ✓ ile paylaşıldı işaretler, geçmiş haftaları açar. Her değişiklik anında
  sayfanın veritabanına kaydedilir (koleksiyon `plan`, klasör başına bir kayıt: `at` = day | posted | queue | spare, `date`, `time`,
  `order`, `note`, `url`, `kind`, `work`). Anahtar ya da kurulum yok. Finder'daki Takvim sekmesi bu sayfaya açılır.
- `calendar.json` bu sayfanın kopyası (finder'ın rozetleri, ✓'leri ve Feed buradan okur). **Değiştirmeden önce eşitle:**
  ArtifactData `list` (collection `plan`, `out_dir` ile) → `python3 tools/plan_page.py pull <out_dir>`. Bir post paylaşıldıysa ya da
  takvime bir şey eklenecekse önce sayfanın veritabanına yaz (ArtifactData `set`/`batch`, `if_version` ile), sonra pull et.
- Yeni post klasörleri eklenince sayfanın kataloğunu yenile: `python3 tools/build_index.py` → `python3 tools/plan_page.py page` →
  Artifact tool ile aynı url'ye yeniden yayınla (`build/plan/index.html` ve yeni `t/*.jpg` dosyaları).
- Paylaşım günleri **Pazartesi, Çarşamba, Cuma, Cumartesi**, 19:00. Takvim bu haftanın pazartesisinden başlar, yaklaşık 1 ay gösterir;
  tarihsiz olanlar sırayla `queue`'da, yedekler `spare`'de. Aşağıdaki haftalık tablolar eski plandır.

## Ritim: haftada 4 post, 2026 önde (Yiğit, 16 Kasım 2026)

| gün | 19:00 | ne |
| --- | --- | --- |
| Pzt | Reel | 2026, haftanın en güçlüsü; ana hesaptan Story |
| Çrş | Carousel | editoryel ile 2026 detay / portfolyo carousel'i dönüşümlü |
| Per | Reel | 2026: süreç, boyama kaydı ya da portfolyo |
| Cmt | Reel | **arşiv günü:** 2019–2020 işleri, haftada bir |

- 2026 asıl yön; 2019–2020 işleri yalnızca Cumartesi arşiv gününde.
- details kitabı 14 Kasım'da paylaşılmadı → **Per 19 Kasım**, paylaşınca profile sabitle.
- Trial Reel bu hesapta dağıtılmıyor (A: 3 saatte 2 görüntülenme); testler normal paylaşımla.
- 12–13. haftalarda Pzt/Per'de 2026 Reel'i kalmadığı için yer tutucu arşiv var; yeni 2026
  içeriği (süreç kayıtları, yeni çekimler) gelince değişir.

## Neden bu yapı

Kaynak: `gpt-plan/research` (01–04) + `ig-plan`, `ig-reel`, `ig-carousel`, `ig-profile`.

1. **Reel, takipçi olmayana ulaşan ana format.** Haftada 3 Reel.
2. **Hook:** her Reel'in ilk 2 sn'si bütün turun hızlı hali + ince çubuk; tek ses zen çanı
   (voice.md). Sonrası kendi temposunda.
3. **Gerçek boyama kaydı:** caprocorn ve 7 fam kayıtları ilk iki haftada (T23). sept neuf kaydı düşük kalite, yedekte.
4. **Kitap erken ve sabitli:** details kitabı 14 Kasım'da çıkar ve hemen profile sabitlenir.
   16 ve 19 Kasım'daki ilk keşif Reel'lerinden profile gelenler bütün işi tek videoda görür
   (ig-profile: sabitlenen 3 post en kaldıraçlı alan; araştırma T14, T22).
5. **Trial Reels:** her Perşembe arşiv Reel'i önce takipçi olmayanlara.
6. **Gönderilebilir carousel:** editoryel seriler Çarşamba (T07, T57).
7. **Özgünlük:** her dosya bir kez yüklenir; sil-yükle, pod, giveaway yok (T18, TK14).
8. **Tekrar etmeyen grid:** aynı eser 14 günden önce tekrar gelmez (kontrol edildi).
9. **Kapaklar:** hepsi aynı düzende, sol üstte %60 (voice.md). Grid'i finder'daki Feed'de gör.

## Ana hesaptan Story (haftada bir)

Ana hesap kapalı (~850 organik takipçi), Collab olmuyor. Haftanın en güçlü postunda ana
hesaptan Story: postu paylaş, üzerine @yigitozen.art bahsetmesi. Haftada en fazla bir: 11 Kasım
Angora, 16 Kasım gxd B, sonra her Pazartesi Reel'i (14 Kasım kitapta yok). Angora'nın 449 görüntülenmesinin arkasında bu vardı. Haftada bir:
diğer postlar hesabın kendi gücüyle ölçülsün; log'da Story'li postlar ayrı işaretli.

## Her yayın günü

- Paylaşmadan önce 15–20 dk: ~10 yorum (5 akran, 3 orta büyüklükte ressam, 2 galeri/sayfa).
  Yalnızca resimde gördüğün somut bir şey; DM yok, portföy yok. `/ig-comment` yazar.
- Paylaştıktan sonraki ilk saat: gelen her yoruma cevap (`/ig-reply`).
- Story: postu Story'ye paylaş, isteğe bağlı bir detay karesi, yazısız.

## Sabitlenecek 3 post

1. details kitabı (14 Kasım) · 2. en iyi boyama kaydı Reel'i (16 veya 19 Kasım) ·
3. birds editoryeli (18 Kasım).

## Deneyler (tek değişken)

| tarih | soru |
| --- | --- |
| 16 Kas | **hook testi** (gxd detay, 3 Trial Reel): A yazısız / B ilk 3 sn başlık / C başlık + künye. Kazanan açılış sonraki Reel'lere |
| 11–29 Kas | zemin ölçümleri |
| 14, 21 Ara | müzik: Reels'te yükselen ses / kendi seçtiğin parça |
| 24 Ara – 3 Oca | tatil, deney yok |
| 4, 11 Oca | uzunluk: %20 kısa kurgu |
| 18 Oca | profil: sabitlenen 3 postun sırası |

Kazanan izlenmeyle seçilmez: gönderiden gelen takip → takipçi olmayanlara erişim →
gönderme/kaydetme → izlenme.

## Ölçüm

Her postun 72. saatinde: takipçi olmayanlara erişim %, gönderiden gelen takip, gönderme,
kaydetme, ilk 3 sn'de kalma (skip rate), ortalama izlenme. Görünmeyen alan "yok", sıfır
değil. Değerleri yapıştır, `log.md`'ye işlenir; Pazar `/ig-audit`.

## Yedek

Takvime girmeyen Reel'ler `calendar.json` → `spare`; tek resimler `posts/single/`. Bir gün
kaçarsa ya da bir post sorun çıkarırsa yerine girer, takvimin kalanı kaymaz.

## Takvim

### Hafta 1 · 09.11–15.11

| gün | format | eser | klasör | not |
| --- | --- | --- | --- | --- |
| Çrş 11.11 | Reel · detay | Angora Mergvs (2026) | `posts/kopstal/angora-mergvs-details/` | paylaşıldı · ana hesaptan Story |
| Per 12.11 | Reel · boyama kaydı | viperella (2020) | `posts/milan/viperella-footage/` | paylaşıldı |
| Cum 13.11 | Tek resim | penguin is not a friend, only a sinner (2023) | `posts/single/penguin-is-not-a-friend-only-a-sinner/` | paylaşıldı (iki sayfa: kapak + resim) |

### Hafta 2 · 16.11–22.11

| gün | format | eser | klasör | not |
| --- | --- | --- | --- | --- |
| Pzt 16.11 | Reel · detay | Gxd is AFK, We banned it (2026) | `posts/kopstal/gxd-is-afk-we-banned-it-details/` | gxd B (reel-B-baslik.mp4, cover-reel-B-baslik.jpg): büyük başlık + Laura sesi, müzikte orijinal ses açık. Ana hesaptan Story. Kıyas: Angora (Story ile 449) |
| Çrş 18.11 | Carousel · editoryel | birds (editoryel) | `posts/editorial/birds/` | editoryel |
| Per 19.11 | Reel · portfolyo | details (kitap) | `posts/portfolio/details-book-stacked/` | portfolyo: details kitabı (14 Kasım'dan ertelendi). Paylaşınca profile sabitle |
| Cmt 21.11 | Reel · detay | the assassination of the crow (2019) | `posts/milan/the-assassination-of-the-crow-details/` | arşiv günü: 2019–2020 |

### Hafta 3 · 23.11–29.11

| gün | format | eser | klasör | not |
| --- | --- | --- | --- | --- |
| Pzt 23.11 | Reel · müzikli detay / stüdyo | Virgil on Virtual Cage (final_final-finalV9) (2026) | `posts/montage/virgil-barricade-studio/` | Son V4; kapak, caption, 5 hashtag hazır. Saat geçse de paylaşım bekliyor. Ana hesaptan Story |
| Çrş 25.11 | Carousel · süreç | Painstaking (2026) | `posts/process-carousel/painstaking/` | portfolyo / 2026 detay carousel slotu |
| Per 26.11 | Reel · süreç | gary grills cooper (2026) | `posts/kopstal/gary-grills-cooper-process/` | 2026 Reel: süreç, kayıt ya da portfolyo |
| Cmt 28.11 | Reel · detay | cute but unemployed cartoon figure (2020) | `posts/milan/cute-but-unemployed-cartoon-figure-details/` | arşiv günü: 2019–2020 |

### Hafta 4 · 30.11–06.12

| gün | format | eser | klasör | not |
| --- | --- | --- | --- | --- |
| Pzt 30.11 | Reel · detay | Virgil on Virtual Cage (final_final-finalV9) (2026) | `posts/kopstal/virgil-on-virtual-cage-final-final-finalv9-details/` | Ana hesaptan Story (postu paylaş + bahsetme) |
| Çrş 02.12 | Carousel · editoryel | chairs (editoryel) | `posts/editorial/chairs/` | editoryel |
| Per 03.12 | Reel · süreç | Angora Mergvs (2026) | `posts/kopstal/angora-mergvs-process/` | 2026 Reel: süreç, kayıt ya da portfolyo |
| Cmt 05.12 | Reel · detay | baby rights 101 (2020) | `posts/milan/baby-rights-101-details/` | arşiv günü: 2019–2020 |

### Hafta 5 · 07.12–13.12

| gün | format | eser | klasör | not |
| --- | --- | --- | --- | --- |
| Pzt 07.12 | Reel · detay | s(t)lop (2026) | `posts/kopstal/s-t-lop-details/` | Ana hesaptan Story (postu paylaş + bahsetme) |
| Çrş 09.12 | Carousel · detay | walls of perception (2026) | `posts/details/walls-of-perception/` | portfolyo / 2026 detay carousel slotu |
| Per 10.12 | Reel · süreç | articulo attack on mandarin (2026) | `posts/kopstal/articulo-attack-on-mandarin-process/` | 2026 Reel: süreç, kayıt ya da portfolyo |
| Cmt 12.12 | Reel · boyama kaydı | caprocorn sister: war, plague, earthquake (2020) | `posts/milan/caprocorn-sister-war-plague-earthquake-footage/` | arşiv günü: 2019–2020 |

### Hafta 6 · 14.12–20.12

| gün | format | eser | klasör | not |
| --- | --- | --- | --- | --- |
| Pzt 14.12 | Reel · detay | Painstaking (2026) | `posts/kopstal/painstaking-details/` | Ana hesaptan Story (postu paylaş + bahsetme) |
| Çrş 16.12 | Carousel · editoryel | crossed eyes (editoryel) | `posts/editorial/crossed-eyes/` | editoryel |
| Per 17.12 | Reel · süreç | Gxd is AFK, We banned it (2026) | `posts/kopstal/gxd-is-afk-we-banned-it-process/` | 2026 Reel: süreç, kayıt ya da portfolyo |
| Cmt 19.12 | Reel · detay | ciao capo, sono squalo (2020) | `posts/milan/ciao-capo-sono-squalo-details/` | arşiv günü: 2019–2020 |

### Hafta 7 · 21.12–27.12

| gün | format | eser | klasör | not |
| --- | --- | --- | --- | --- |
| Pzt 21.12 | Reel · detay | gary grills cooper (2026) | `posts/kopstal/gary-grills-cooper-details/` | Ana hesaptan Story (postu paylaş + bahsetme) |
| Çrş 23.12 | Carousel · detay | s(t)lop (2026) | `posts/details/s-t-lop/` | portfolyo / 2026 detay carousel slotu |
| Per 24.12 | Reel · süreç | walls of perception (2026) | `posts/kopstal/walls-of-perception-process/` | 2026 Reel: süreç, kayıt ya da portfolyo |
| Cmt 26.12 | Reel · detay | cellular spleens (2020) | `posts/milan/cellular-spleens-details/` | arşiv günü: 2019–2020 |

### Hafta 8 · 28.12–03.01

| gün | format | eser | klasör | not |
| --- | --- | --- | --- | --- |
| Pzt 28.12 | Reel · detay | sept neuf (2026) | `posts/kopstal/sept-neuf-details/` | Ana hesaptan Story (postu paylaş + bahsetme) |
| Çrş 30.12 | Carousel · editoryel | shoes (editoryel) | `posts/editorial/shoes/` | editoryel |
| Per 31.12 | Reel · süreç | 7 fam board game (2026) | `posts/kopstal/7-fam-board-game-process/` | 2026 Reel: süreç, kayıt ya da portfolyo |
| Cmt 02.01 | Reel · detay | guarding holy mountains from malice (2019) | `posts/milan/guarding-holy-mountains-from-malice-details/` | arşiv günü: 2019–2020 |

### Hafta 9 · 04.01–10.01

| gün | format | eser | klasör | not |
| --- | --- | --- | --- | --- |
| Pzt 04.01 | Reel · detay | articulo attack on mandarin (2026) | `posts/kopstal/articulo-attack-on-mandarin-details/` | Ana hesaptan Story (postu paylaş + bahsetme) |
| Çrş 06.01 | Carousel · detay | Virgil on Virtual Cage (final_final-finalV9) (2026) | `posts/details/virgil-on-virtual-cage-final-final-finalv9/` | portfolyo / 2026 detay carousel slotu |
| Per 07.01 | Reel · detay | walls of perception (2026) | `posts/kopstal/walls-of-perception-details/` | 2026 Reel: süreç, kayıt ya da portfolyo |
| Cmt 09.01 | Reel · detay | the family dinner after a night in jaïl (2020) | `posts/milan/the-family-dinner-after-a-night-in-jail-details/` | arşiv günü: 2019–2020 |

### Hafta 10 · 11.01–17.01

| gün | format | eser | klasör | not |
| --- | --- | --- | --- | --- |
| Pzt 11.01 | Reel · 3D model | Angora Mergvs (2026) | `posts/kopstal/angora-mergvs-model/` | Ana hesaptan Story (postu paylaş + bahsetme) |
| Çrş 13.01 | Carousel · editoryel | platforms (editoryel) | `posts/editorial/platforms/` | editoryel |
| Per 14.01 | Reel · süreç | sept neuf (2026) | `posts/kopstal/sept-neuf-process/` | 2026 Reel: süreç, kayıt ya da portfolyo |
| Cmt 16.01 | Reel · detay | duality of the angelic summarization (2019) | `posts/milan/duality-of-the-angelic-summarization-details/` | arşiv günü: 2019–2020 |

### Hafta 11 · 18.01–24.01

| gün | format | eser | klasör | not |
| --- | --- | --- | --- | --- |
| Pzt 18.01 | Reel · detay | 7 fam board game (2026) | `posts/kopstal/7-fam-board-game-details/` | Ana hesaptan Story (postu paylaş + bahsetme) |
| Çrş 20.01 | Carousel · detay | articulo attack on mandarin (2026) | `posts/details/articulo-attack-on-mandarin/` | portfolyo / 2026 detay carousel slotu |
| Per 21.01 | Reel · süreç | Virgil on Virtual Cage (final_final-finalV9) (2026) | `posts/kopstal/virgil-on-virtual-cage-final-final-finalv9-process/` | 2026 Reel: süreç, kayıt ya da portfolyo |
| Cmt 23.01 | Reel · detay | When the Darkness surrounds, be among those who burn the Great Fire (2020) | `posts/milan/when-the-darkness-surrounds-be-among-those-who-burn-the-great-fire-details/` | arşiv günü: 2019–2020 |

### Hafta 12 · 25.01–31.01

| gün | format | eser | klasör | not |
| --- | --- | --- | --- | --- |
| Pzt 25.01 | Reel · detay | victim psycho-logique II : the peachy pharaoh connects with the chair (2019) | `posts/milan/victim-psycho-logique-ii-the-peachy-pharaoh-connects-with-the-chair-details/` | yer tutucu: 2026 Reel'i bitti, yeni 2026 içeriği gelince değişir. Ana hesaptan Story |
| Çrş 27.01 | Carousel · detay | gary grills cooper (2026) | `posts/details/gary-grills-cooper/` | portfolyo / 2026 detay carousel slotu |
| Per 28.01 | Reel · detay | morbid forebodings triggered by childish landscape (2019) | `posts/milan/morbid-forebodings-triggered-by-childish-landscape-details/` | yer tutucu: 2026 Reel'i bitti, yeni 2026 içeriği gelince değişir |
| Cmt 30.01 | Reel · detay | sin over black matter (2019) | `posts/milan/sin-over-black-matter-details/` | arşiv günü: 2019–2020 |

### Hafta 13 · 01.02–07.02

| gün | format | eser | klasör | not |
| --- | --- | --- | --- | --- |
| Pzt 01.02 | Reel · detay | wings of abyss (2019) | `posts/milan/wings-of-abyss-details/` | yer tutucu: 2026 Reel'i bitti, yeni 2026 içeriği gelince değişir. Ana hesaptan Story |
| Çrş 03.02 | Carousel · detay | 7 fam board game (2026) | `posts/details/7-fam-board-game/` | portfolyo / 2026 detay carousel slotu |
| Per 04.02 | Reel · detay | How to materialize your loneliness by using an animal in somewhere concrete or technologic (2019) | `posts/milan/how-to-materialize-your-loneliness-by-using-an-animal-in-somewhere-concrete-or-technologic-details/` | yer tutucu: 2026 Reel'i bitti, yeni 2026 içeriği gelince değişir |
| Cmt 06.02 | Reel · detay | amor cathedra (2019) | `posts/milan/amor-cathedra-details/` | arşiv günü: 2019–2020 |

## 23 Kasım 2026 · son kullanıcı seçimi

Takvimde 23 Kasım kaydı Virgil müzikli V4 montajıdır; Gary süreç videosu yedeğe alındı. Tarih ve 19:00 plan saati korunur, açık durum `ready` olduğu için saatten dolayı “geçti” sayılmaz. Paylaşılmış olarak işaretlenmedi. Diğer tarihler değiştirilmedi; güncel sıra için `calendar.json` esas alınır. Ses bu post için kullanıcının açık talebiyle gömülüdür. Kapak `tools/covers.py` şablonuyla, caption künye ve beş hashtag ile hazırlandı.
