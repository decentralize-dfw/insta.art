# Playbook

1 Aralık 2026 · 13 post ve iki telefon ölçümünden (22 Kasım, 1 Aralık) çıkan formatlar. Tek bir format yok: her formatın bir **rolü** var ve hafta, rolleri karıştırarak kurulur. Sayılar Analytics sekmesinde, gerekçeler Analytics analiz sekmesinde.

## Dört kural (bütün formatlar için)

1. **Kısa kazanır.** Reels sekmesi ve Explore'dan gelen görüntülenme, reel kısaldıkça düzenli olarak artıyor: 11 sn'de 197, 15 sn'de 131, 33 sn'de 91, 63 sn'de 43 (8 reel'in hepsi bu sıraya uyuyor). Ortalama izleme süre ne olursa olsun 4–9 sn. **Reel'de üst sınır 15 sn, hedef 5–11 sn.**
2. **Ekranda küçük beyaz yok.** Reel'in hızlı kısmında her kare kenardan kenara dolu. Beyaz, yalnız bitmiş resmin etrafında (resim kesilmez) ve logo karesinde.
3. **Okunur resim tek başına, karmaşık resim detayla.** Tek bakışta okunan resimler (sept neuf, gxd, penguin) tek resim olarak en çok beğeniyi alıyor. Karmaşık resimler (kreatine) tek başına daha az, detay montajında daha iyi.
4. **Erişim, tepki ve takip ayrı işler.** Keşif için kısa reel, tepki için montaj, takip için resmin tamamı ve profil. Ana hesabın getirebileceği takip doldu (13 postta 19 takip); büyüme artık keşiften gelecek.

## Roller

| rol | ne ölçülür | en iyi örnek |
| --- | --- | --- |
| **Keşif** | Reels sekmesi + Explore görüntülenmesi, yeni kitle (yaş, cinsiyet, ülke) | gxd süreç, 11 sn: 197 keşif görüntülenmesi (20 saatte), 18–24 yaş %16, kadın %45, ABD %8 |
| **Tepki** | paylaşım ve beğeni oranı | Virgil montaj: paylaşım %4,6, beğeni %11,6 (ikisi de tipiğin üstünde) |
| **Dönüşüm** | profil ziyareti, bio tıklaması, takip | articulo tek görsel: 14 ziyaret, 3 takip · sept neuf 2 sayfa: 9 ziyaret, 2 bio tıklaması |
| **Çevre** | Story'den gelen görüntülenme | Story günlerinde görüntülemenin %39–47'si |

## Format durumu

| durum | anlamı |
| --- | --- |
| **kesin** | birden fazla postta veriyle çalıştı |
| **koşullu** | çalıştı ama belli bir şartla (kalite, sıklık, resim türü) |
| **test** | veriden çıkan öneri, henüz paylaşılmadı |
| **durdu** | veri çalışmadığını gösterdi |

## Reel formatları

### R1 · Montaj · kesin · rol: tepki ve keşif

- **Yapı:** Virgil V4 düzeni. Kenardan kenara detaylar (hızlı kesme, ilk plan 0,3 sn) → resim 4 × 5 parçadan vuruşla birleşir → bitmiş resim → son vuruş ve logo. Müzik gömülü (Barricade).
- **Süre:** şimdi 12,4–15,7 sn. Sonraki adım 8–10 sn'lik kısa sürüm (R5).
- **Ne zaman:** karmaşık resimler ve çok eserli seçkiler (Kopstal, genel). Detaylar resmi taşıyor.
- **Kanıt:** Virgil: 306 görüntülenme, %43'ü keşiften (Story olmadan), izlenen pay %40, paylaşım %4,6, beğeni %11,6, 2 takip.
- **Araç:** `tools/montage.py` (tarifler: tek eser, Kopstal, genel).
- **Örnek:** `posts/montage/virgil-barricade-studio` (paylaşıldı, 23 Kasım)

### R2 · Süreç kısa · kesin · rol: keşif

- **Yapı:** aşama fotoğrafları hızlı ileri, bitmiş resim, döngü. Kamera sabit.
- **Süre:** 11 sn ve altı.
- **Ne zaman:** aşama fotoğrafı olan eserler. Haftada en fazla bir; tepki ve takip getirmiyor.
- **Kanıt:** gxd süreç: hesabın en yüksek keşfi (197), atlama %75,2 (tipiğin altı, iyi), en yeni kitle. Ama beğeni %6,4 ve paylaşım %1,5 tipiğin altında, takip 0.
- **Araç:** `tools/processloop.py`, kısaltılmış.
- **Örnek:** `posts/kopstal/gxd-is-afk-we-banned-it-process` (30 Kasım'da 11 sn'lik kısaltılmış hali paylaşıldı; buradaki 16 sn)

### R3 · 3D model · koşullu · rol: niş

- **Yapı:** dönen model, sonra resim.
- **Süre:** 13 sn ve altı.
- **Ne zaman:** ayda en fazla bir. Takip eden "ilginç birkaç kişi" (Yiğit) için; erişim formatı değil.
- **Kanıt:** Angora 3D: keşif süresine göre beklenen yerde (161), ama atlama tipiğin üstünde (%78,7), beğeni, paylaşım, kayıt, yorum oranlarının hepsi tipiğin altında.
- **Örnek:** `posts/kopstal/angora-mergvs-model` (paylaşıldı, 27 Kasım)

### R4 · Boyama kaydı kısa · koşullu · rol: keşif

- **Yapı:** gerçek fırça kaydının en hareketli anı, bitmiş resimle biter.
- **Süre:** 10 sn ve altı.
- **Şart:** kayıt keskin olmalı. 7 fam ve sept neuf kayıtları kullanılmaz.
- **Kanıt:** hesabın en iyi ilk 3 saniyesi viperella kaydında (atlama %69,2). Ama 63 sn olduğu için keşfi en düşük (43). Kısaltılınca ikisinin iyi yanı birleşebilir.
- **Örnek:** `posts/milan/viperella-footage` (paylaşıldı, 12 Kasım; uzun hali, kısaltılacak)

### R5 · Flaş · test · rol: keşif

- **Yapı:** bütün hikâye 5–7 sn'de: 2–3 sn detay flaşları, sonra resmin tamamı ekranda 2 sn, döngü. Yazı yok.
- **Neden:** keşif ile süre arasındaki ilişkinin uzantısı 5 sn'de ~320 keşif görüntülenmesi veriyor (veri aralığının dışında, test şart). Bütün tutma grafiklerinde 5. saniyede izleyicinin ~%20'si kalıyor; 5 sn'lik reel'i kalanların çoğu sonuna kadar izler ve döngüye girer.
- **Ne zaman:** okunur resimler (sept neuf, gxd, penguin).
- **Örnek:** `posts/playbook/r5-flas-sept-neuf` (deneme, 5 sn: 24 detay flaşı, sonra resim; sessiz)

## Carousel ve gönderi formatları

### P1 · Tek resim, 2 sayfa · kesin · rol: dönüşüm ve tepki

- **Yapı:** 1. sayfa kapak düzeninde resim (sol üst, beyaz), 2. sayfa resmin tamamı.
- **Ne zaman:** okunur resimler. Haftada bir.
- **Kanıt:** sept neuf: 455 görüntülenme, 31 beğeni, 7 paylaşım, 9 profil ziyareti, 2 bio tıklaması. Penguin: izleyen başına beğeni %30 (hesabın en yükseği).
- **Araç:** `tools/workposts.py`, `tools/covers.py`.
- **Örnek:** `posts/single/sept-neuf` (paylaşıldı, 25 Kasım)

### P2 · Duvarda, editsiz · kesin · rol: dönüşüm

- **Yapı:** resmin duvarda gerçekten nasıl durduğu: telefonla çekilmiş, editsiz tek fotoğraf. Duvar, ışık, gölge yerinde; kırpma, beyaz zemin, kapak düzeni yok. Tek sayfa.
- **Neden çalışıyor:** resmi bir nesne olarak, gerçek boyutu ve odasıyla gösteriyor. Dijital düzenlenmiş görsellerden farklı okunuyor.
- **Kanıt:** articulo (80x80, 6 Kasım): 14 profil ziyareti, 3 takip; Story olmayan postlar içinde en iyi dönüşüm.
- **Ne zaman:** ayda bir ya da iki; yalnız Yiğit'in kendi çektiği fotoğrafla.
- **Örnek:** `posts/playbook/p2-duvar-articulo` (6 Kasım paylaşımı, Instagram ekranından küçük görüntü)

### P3 · Kısa şerit · koşullu · rol: tepki

- **Yapı:** kreatine'deki kesintisiz detay şeridi, ama kısa: kapakta resmin tamamı, 3–5 sayfa şerit, son sayfa resmin tamamı tam ekran.
- **Ne zaman:** karmaşık resimler.
- **Kanıt:** kreatine 19 sayfa: beğeni ilk iki kartta (11 ve 5), sonra 0; izleyen başına beğeni %13 (gönderilerin en düşüğü). Uzun şerit kaydırılmıyor.
- **Araç:** `tools/panorama.py`.
- **Örnek:** `posts/details/kreatine-klaude-kettlebell` (paylaşıldı, 21 Kasım; 19 sayfalık uzun hali)

### P4 · Editoryel tema · koşullu · rol: çevre

- **Yapı:** tema (kuşlar, sandalyeler...) üstüne en fazla 9 sayfa, 3 × 3 kolaj kapak.
- **Kanıt:** birds 14 sayfa: 61 izleyici, %87'si takipçi. Keşfe gitmiyor; takipçiye arşivi gösteriyor.
- **Ne zaman:** ayda bir.
- **Örnek:** `posts/editorial/birds` (paylaşıldı, 18 Kasım)

### P5 · Süreç carousel'i · test

- painstaking 4 Aralık'ta ölçülecek. Referans: sept neuf (izleyici, kart beğenisi, profil ziyareti, takip).
- **Örnek:** `posts/process-carousel/painstaking`

## Melez formatlar

Çalışan iki formatın iyi tarafını birleştirir. Hepsi **test**; her biri tek bir değişkeni dener. Örneklerin çoğu bu playbook için üretildi, henüz paylaşılmadı.

### M1 · Montaj flaş · test · rol: tepki ve keşif

- **Yapı:** montajın hızlı kısmı 3 sn (müziğin yükselişi) → resim müziğin vuruşunda tam ekran gelir, 2,5 sn kalır. Toplam 5,5 sn, Barricade gömülü.
- **Birleştirdiği:** R1'in tepkisi + R5'in kısalığı.
- **Eser:** okunur resimler (gxd, sept neuf).
- **Örnek:** `posts/playbook/m1-montaj-flas-gxd` (deneme, 5,5 sn)

### M2 · Süreç flaş · test · rol: keşif

- **Yapı:** aşamalar yaklaşık 2 sn'de (her biri 1/6 sn) → bitmiş resim 2,5 sn → döngü. Toplam 4,3 sn, sessiz.
- **Birleştirdiği:** R2'nin keşfi + R5'in kısalığı.
- **Eser:** aşama fotoğrafı olan dikey resimler (gary, walls, virgil).
- **Örnek:** `posts/playbook/m2-surec-flas-gary` (deneme, 4,3 sn)

### M3 · Süreçten montaj · test · rol: tepki

- **Yapı:** montajın hızlı kısmı detaylar yerine aşama fotoğraflarından, resim boyandığı sırayla → bitmiş resim 4 × 5 parçadan vuruşla birleşir → logo. V4 düzeni ve sesi.
- **Birleştirdiği:** R1'in müziği ve birleşmesi + R2'nin hikâyesi.
- **Not:** aşama fotoğrafları 1.100–1.200 px; tam ekranda biraz büyütülüyor.
- **Örnek:** `posts/playbook/m3-surecten-montaj-virgil` (deneme, 12,4 sn)

### M4 · Kayıt + montaj · test · rol: keşif ve tepki

- **Yapı:** ilk 2 sn gerçek fırça kaydı (hesabın en iyi ilk 3 saniyesi kayıttaydı) → montaj.
- **Şart:** keskin kayıt. Elimizdeki kayıtlar tam ekran için yetersiz (viperella 760 px); yeni çekim gerekir.
- **Örnek:** `posts/milan/viperella-footage` (en yakın örnek: kaydın kendisi)

### M5 · 3D + resim · test · rol: niş

- **Yapı:** model 3 sn döner → resim 2 sn. Toplam 5 sn, sessiz.
- **Birleştirdiği:** R3'ün nişi + P1'in okunurluğu.
- **Örnek:** `posts/playbook/m5-3d-resim-angora` (deneme, 5 sn)

### M6 · Resim + şerit carousel · test · rol: dönüşüm ve tepki

- **Yapı:** 1. sayfa resim kapak düzeninde → 3–4 sayfa kesintisiz detay şeridi → son sayfa resmin tamamı tam ekran.
- **Birleştirdiği:** P1'in dönüşümü + P3'ün detayı, kısa.
- **Eser:** karmaşık resimler.
- **Örnek:** `posts/playbook/m6-resim-serit-virgil` (deneme, 6 sayfa)

### M7 · İkiz post · test · rol: keşif sonra dönüşüm

- **Yapı:** aynı eser önce reel (keşif), iki hafta sonra 2 sayfa tek resim (dönüşüm). Reel'den gelen yabancı, resmi profilde bir daha görür.
- **Örnek:** `posts/kopstal/gxd-is-afk-we-banned-it-process` + `posts/single/gxd-is-afk-we-banned-it`

### M8 · Kitap flaş · test · rol: tepki

- **Yapı:** kitabın elde çevrilişi, 5–6 sn.
- **Şart:** yeni çekim gerekir.
- **Kanıt:** kitap reel'inin paylaşım oranı %4,5 (hesabın en yükseklerinden), ama 45 sn olduğu için keşfi düşük.
- **Örnek:** `posts/portfolio/details-book-stacked` (en yakın örnek: 45 sn'lik hali)

## Duranlar

Veri çalışmadığını gösterdi; bu formatlar takvime girmez.

### D1 · Uzun detay pan'ı · durdu

- **Neden:** 25 sn üstü reel'lerde keşif 43–103, izlenen pay %11–21.
- **Örnek:** `posts/kopstal/angora-mergvs-details` (33 sn; takipleri Story'den geldi)

### D2 · Büyük başlık ve yapay ses · durdu

- **Neden:** gxd B: atlama %79,8, tipiğin üstünde (hesabın en kötüsü).
- **Örnek:** `posts/kopstal/gxd-is-afk-we-banned-it-details` (reel-B-baslik.mp4)

### D3 · Trial reel · durdu

- **Neden:** bu hesapta dağıtılmadı (3 saatte 2 görüntülenme).
- **Örnek:** `posts/kopstal/gxd-is-afk-we-banned-it-details` (reel.mp4)

### D4 · Düşük kaliteli boyama kaydı · durdu

- **Neden:** 7 fam ve sept neuf kayıtları bulanık ve kaymış (Yiğit).
- **Örnek:** `posts/kopstal/7-fam-board-game-footage`

## Haftalık karışım

| gün | rol | format | Story |
| --- | --- | --- | --- |
| Pzt | tepki | R1 montaj (ya da M1) | ana hesaptan Story |
| Çrş | dönüşüm | P1 tek resim, 2 sayfa (okunur resim) | yok |
| Per | keşif | R2 süreç kısa, R5 flaş ya da M2 | yok: keşfi temiz ölçmek için |
| Cmt | dönüşüm / çevre | P3 kısa şerit, M6 ya da P4 editoryel; ayda bir R3 3D | yok |

Arşiv (2019–2020) 2 Ocak'tan sonra Cumartesileri, aynı formatlarla: okunur arşiv resmi P1, karmaşık olan R1.

## Resim türü → format

Öneri; Yiğit düzeltir.

| tür | eserler (öneri) | reel | gönderi |
| --- | --- | --- | --- |
| **Okunur**: tek ya da iki ana figür, küçük ekranda bile okunuyor | sept neuf, gxd, penguin, gary grills cooper, walls of perception, 7 fam | R5 flaş, M1, M2 | P1, P2 (duvarda) |
| **Karmaşık**: çok figür, yoğun yüzey | kreatine, articulo, virgil, painstaking (triptik) | R1 montaj, M3 | P3, M6 |

## Her format için çekim ve kurgu kuralları

- **İlk kare:** en okunur şey (yüz, figür, bitmiş resmin tamamı). Soyut yüzey, boş zemin, siyah kare, logo ile açılmaz.
- **Reel'de yazı yok.** Açıklama: başlık, künye, 5 hashtag.
- **Kapak:** kapak düzeni (`tools/covers.py`): sol üst, %10 kenar, %60.
- **Ses:** montajda gömülü müzik. Diğerlerinde müziği Yiğit uygulamada ekler; hangi müzik eklendiği log'a yazılır.
- **Kalite:** her video takvime girmeden önce karelerine bakılır. Bulanık, kaymış, siyah köşeli kare varsa önerilmez.

## Ölçüm ve test

- **Her post 24. ve 72. saatte:**
  - atlama oranı
  - ortalama izleme ve izlenen pay
  - kaynaklar (Reels sekmesi, Explore, Stories, Feed, Profil)
  - paylaşım, kayıt, beğeni oranı
  - profil ziyareti, bio tıklaması, takip
  - ana hesap repost ve Story bilgisi
  - eklenen müzik
- **Test kuralı:** her testte tek değişken. Sırayla:
  1. **Süre:** M1 (6 sn) ile R1 (12–15 sn), aynı türden resim.
  2. **İlk kare:** montajın ilk planı yüz detayı ya da resmin tamamı.
  3. **Story:** aynı format Story'li ve Story'siz.
  4. **Resim türü:** okunur ve karmaşık resim aynı formatta.
- **Başarı çizgileri:**

  | rol | ölçü | şu an | hedef |
  | --- | --- | --- | --- |
  | Keşif | keşif görüntülenmesi | 163 (son üç reel ort.) | 250+ |
  | Keşif | atlama | %75–79 | %70 altı |
  | Tepki | paylaşım oranı | %1,1–4,6 | %3+ |
  | Dönüşüm | profil ziyaretinden takip | %10 | %20+ |
