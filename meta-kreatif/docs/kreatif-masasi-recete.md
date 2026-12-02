# Diamond Generator — kuyruk işleme reçetesi

Artifact: **Diamond Generator** (eski adı PlanB Kreatif Masası) — (eski artifact linki kaldırıldı)
Masaüstü: `Diamond Generator` kısayolu, Chrome uygulama penceresinde açılır (`--app=<artifact>`; ikon `Desktop\09_Kisayollar\Diamond Generator.ico`).
Akış (Sahip, 17 Eki 2026): ürün linki → marka linkten tanınır, markanın kilitli hero şablonu → kredi onayı → 1:1, 4:5, 9:16 statik + video → tek tık ZIP. Ayrıntı: bölüm 12. (Eski akış: şablon seç → link → görsel seç → üret; eski işler salt okunur.)
Tetik: sohbette **"kreatif kuyruğunu işle"**.
Arayüz dili: PlanB Tasarım Dili (grafit, Inter + JetBrains Mono, başlıkta yalnız PlanB logosu, renk yalnız durum sinyali, bekleme durumunda logo yükleyici).

**Asıl şablon: Ekim 26 · Yüzük — kilitli (Sahip, 17 Eki 2026: "bunu kilitleyelim, bu bizim asıl şablonumuz olsun").** Kreatif Masası'nda yeni işte önceden seçili gelir. Ürüne göre yalnız ürünün boyu ve konumu değişir; diğer öğeler yerinde kalır. Kırmızı kutudaki iddia ürün sayfasındaki rozete göre seçilir (Son 90 / Son 10 Günün En Düşük Fiyatı).

## 1. Kit (container boşsa önce geri yükle)
- `sistem/kit` dokümanı: asset parçaları (base64 tgz, `parcalar` sırasıyla) + sha256 (birleştirilip base64 -d edilmiş tgz'nin). Güncel parça id'leri her zaman bu dokümandan okunur.
- Geri yükleme: parçaları `Artifact read` (path = asset id, tek tek) ile indir → sırayla birleştir → `base64 -d` → `tar -xzf` → `/home/claude/meta-kreatif`.
- İçerik: `urun_oku.py` (linkten ürün verisi), `paketle.py` (ZIP), `artifact/diamond_generator.html` (sayfa kaynağı), `render.py`, `sahne.py`, `is_isle.py`, `compose_video.py`, `dekupe.py`, `video_sahne.py`, `ai_istem.py`, `ai_sahne_hazirla.py`, `yerlesim.py`, `kilit.py`, `zemin_renk/` (marka zemin boyama), `brands/zen-pirlanta/` ve `brands/d-diamond/` (bölüm 11), `brands/blue-diamond/` (şablon JSON'ları, fontlar, logolar, jingle, fırsat zeminleri ve kırmızı kutu varyantları, referanslar, kalibrasyon ve zemin scriptleri, `kilit/` altın referansları, `hero_analiz/`, `urunler/*/is_yuzuk/` iş dosyaları).
- Kit değişirse yeniden paketle, parçaları yükle, `sistem/kit` güncelle, eski parçaları sil. Asset sınırı parça başına 20 MiB (v14 kit ~141 MB base64 → 8 parça; önceki sürüm `onceki` alanında).

## 2. Veri yapısı (artifact db)
- `sablonlar/{id}`: ad, kisa, marka, aciklama, motorlar [{id, etiket, kredi}], formatlar, video, alan_adi, onizleme (asset id), sablon_dosyasi, alanlar (şablona özel giriş alanları), sira, asil, kilitli.
  - `bd-ekim-26-yuzuk` — **Ekim 26 · Yüzük — ASIL ŞABLON, KİLİTLİ** (sira 1, `asil: true`, `kilitli: true`) → `brands/blue-diamond/sablon_ekim26_yuzuk.json` (Higgsfield, ürün başına 1 görsel = 4,25 kredi). 16 Eki 2026'da eklendi, 17 Eki 2026'da asıl şablon yapılıp kilitlendi. Yüzükler için. Metin katmanı Ekim 26 ile birebir; zemin + ışık + ürün tek AI sahnesi: lacivert stüdyo, bokeh, saten-parlak yüzey, yatık yüzük, yukarıdan açı ("t1"), nötr ürün rengi. Video sabit kamera, ışıltı yalnız taşlarda.
    - `alanlar`: `kirmizi_kutu` — `oto` (sitedeki rozete göre, varsayılan) | `son90` | `son10`. İşin `ek.kirmizi_kutu` alanına yazılır.
  - `bd-ekim-26` — **Ekim 26** (sira 2) → `brands/blue-diamond/sablon_ekim26.json` (kod, ücretsiz). 15 Eki 2026: Son 90 Günün En Düşük Fiyatı kutusu + 3 taksit rozeti + saten zemin; gerçek packshot dekupe. Yüzük dışı ürünler için. Sabit sürüm; geliştirme `sablon_firsat.json` üzerinde.
  - `bd-hero` (sira 3) → `brands/blue-diamond/sablon_hero.json` (kod ücretsiz veya Higgsfield saten, 1 kredi)
  - `zen-ekim-26-yuzuk` (Zen Pırlanta, `zenpirlanta.com`) ve `dd-ekim-26-yuzuk` (D Diamond, `ddiamond.com.tr`): asıl, kilitli (bölüm 11). `alanlar`: `rozet` (zorunlu: son90 / son30 / rozetsiz) ve `eski_fiyat` (sitede yoksa elle).
  - Asıl şablonlarda `video_formatlar: ["1x1","4x5","9x16"]`.
- `isler/{id}`: sablon, url, motor, ek, durum, urun {kod, baslik, ad, fiyat, eski_fiyat}, gorseller [{id, etiket, kaynak}], secilen, ciktilar [{format, tur, id, dosya}], mesaj, revize, olusturma, guncelleme.
  - v2 (Diamond Generator): `surum: 2`, `marka`, `kredi` (onay ekranında gösterilen tutar), `onay` {zaman, kredi}, `zip_ad`, isteğe bağlı `zip` (ZIP asset id; yoksa sayfa ZIP'i kendisi kurar). Kimlik `<bd|zen|dd>-<kod>-<ts36>`. `ornek: true` olanlar kilit referansı örnekleri.
- `zeminler/{id}`: `marka` alanı ile filtrelenir (Blue Diamond / Zen Pırlanta / D Diamond); `master_uzanti` (jpg) indirme adını belirler.

## 3. Durumlar
| Durum | Kim bekliyor | Sonraki |
|---|---|---|
| link | Claude | ürünü oku; yeni iş (`surum: 2`) → onay, eski iş → gorsel_sec |
| onay | Sahip | kredi tutarını gör, Onayla ve üret → uretilecek (sohbetten onay da geçerli) |
| gorsel_sec | Sahip | görsel seç, adı/fiyatı düzelt, Üret → uretilecek |
| uretilecek | Claude | üret → hazir (kredili motorda önce maliyet onayı) |
| hazir | Sahip | indir veya Revize iste → revize |
| revize | Claude | notu uygula, yeniden üret → hazir |
| hata | Sahip | `mesaj` alanında neden |

## 4. İşleme adımları
1. `isler` içinde durumu link / uretilecek / revize olanları sorgula.
2. **link:**
   - Ürün sayfasını tarayıcıyla oku (WebFetch robots nedeniyle reddediliyor): başlık, karat, güncel fiyat, eski fiyat, ürün kodu, **fiyat rozeti** ("SON 90 GÜNÜN EN DÜŞÜK FİYATI" / "SON 10 GÜNÜN EN DÜŞÜK FİYATI"). Rozeti ürünün kendi bloğundan oku (h1'in üst bloğu); sayfanın altındaki öneri kartlarında başka ürünlerin rozetleri de var.
   - Sayfa adresi stok kodundan farklı olabilir (ör. 9500178646 → `/pirlantali-yuzuk-2000351455.html`). Kod sitemap'te yoksa `/sitemap-image.xml` içinde kodu geçen görselin `<loc>` sayfası bulunur.
   - Kreatifteki ad: `"{ct} ct {tip}"`, ör. "0,15 Karat Özel Tasarım Pırlanta Tektaş Yüzük" → "0,15 ct Tektaş"; "0,43 Karat Oval Pırlanta Tektaş Yüzük" → "0,43 ct Oval Tektaş".
   - Ürün görselleri bu ortamdan ve Higgsfield `media_import_url` ile indirilemiyor (403). Tarayıcıda ürün sayfası açıkken aynı alan adından alınır: `fetch('/resim/urun_yeni/<klasör>/<dosya>')` (img. alt alanı webp'ye sıkıştırılmış verir; www yolu orijinal PNG/JPG). Görsel yolları sayfadaki `img` etiketlerinden (`urun_yeni` + ürün kodu) okunur.
   - Görselleri asset olarak yükle, `gorseller` listesine yaz, durumu `gorsel_sec` yap.
3. **uretilecek — kod şablonları (Ekim 26, Hero):**
   - Seçili asset'i indir.
   - Hazırla: `is.json` (urun → `urun`, fiyat → `price`, eski_fiyat → `old_price`, + `ek`).
   - Çalıştır: `python is_isle.py --sablon <sablon_dosyasi> --data is.json --gorsel <dosya> --dekupe --video --cikti <dir> --ad BD_<kod>_<sablon>`.
   - Çıktı panosunu gözle kontrol et: ürün yerleşimi, ışıltı noktaları, rozet ile boşluk.
   - Çıktıları asset olarak yükle; `ciktilar`, `mesaj` ve `durum: hazir` yaz. Revizede eski çıktı asset'lerini sil.
4. **uretilecek — Ekim 26 · Yüzük (asıl şablon, AI sahne):**
   1. Ürünün tüm packshot'larını (önden, yandan, varsa kombin) Higgsfield'a yükle: `media_upload` (files[] ile toplu) → tarayıcıda ürün sayfası açıkken `fetch(yol)` → blob → `fetch(upload_url, {method: 'PUT', headers: {'Content-Type': <tip>, 'If-None-Match': '*'}, body: blob})` (imzalı başlıklar `content-type;host;if-none-match`; 200 dönmeli) → `media_confirm`. Kontrol için yerel kopya: `media_upload` sonucundaki `url` (cloudfront) curl ile indirilir → `brands/blue-diamond/urunler/<kod>/packshot/`.
   2. Packshot'lara bakarak İngilizce ürün tarifi yaz: taş şekli ve boyu (ct), tırnak sayısı ve şekli, taş yuvası, omuz taşları (adet), band, iç gravür, metal rengi. Renkli taşta rengin taşın kendi rengi olduğu ve canlı kalacağı yazılır. Örnek: şablondaki `uretim.ai.ornek_tarif`; 17 Eki 2026 hero'larının tarifleri `urunler/<kod>/is_yuzuk/tarif.txt`.
   3. İstemi üret: `python ai_istem.py --sablon brands/blue-diamond/sablon_ekim26_yuzuk.json --tarif "<tarif>" --referans <media_id> ...` → çıktı doğrudan `generate_image` params'ıdır (stil referansı en sona otomatik eklenir).
   4. `get_cost` ile maliyeti bildir (4,25 kredi / görsel), Sahip onaylayınca üret. Tek görsel yeterli; ürün sadakati şüpheliyse 2 görsel.
   5. Master'ı indir; ürün fotoğrafıyla karşılaştır: orta taş boyu ve şekli, tırnak şekli, omuz taşı sayısı, gravür, metal rengi. Küçük boyda da kontrol et (9:16'da ürün ~500 px). Belirgin sapma varsa (ör. taş büyümüş) Sahip'e sorup yeniden üret. 17 Eki 2026: oval taşın alt ucu (pavyon) görününce küçük boyda armut taş gibi okundu; tarife "symmetric oval, rounded equally at both ends, never pear-shaped; pavilion hidden inside the setting" eklenince düzeldi.
   6. `is.json` hazırla (urun, price, old_price, **kirmizi_kutu**; gerekirse `yerlesim`, bkz. bölüm 6; renkli taşta `renkli_tas`), sonra plakalar: `python ai_sahne_hazirla.py --master <png> --sablon <şablon> --data is.json --cikti <sahne_dir>` (iç boşluğu ürün maskesinden çıkarır, ürün rengini nötrler, yansımayı kısar/bulanıklaştırır, ürünü kurallara göre yerleştirir, gerekirse zemini yerelde genişletir; 1x ve video için 2x plaka).
      - **Kırmızı kutu:** `kirmizi_kutu` = `son90` yalnız ürün sayfasında "SON 90 GÜNÜN EN DÜŞÜK FİYATI" rozeti varsa; "SON 10 GÜNÜN" rozetinde `son10`. Rozet yoksa üretme, Sahip'e sor. İşte `oto` seçiliyse rozet sayfadan okunup buna çevrilir (render `oto` kabul etmez).
      - Yerleşim kontrolü: `<sahne_dir>/_yerlesim_kontrol.jpg` aç ve `sahne.json` → `yerlesim` oku: her format `uygun: true`, `bosluk_px` değerleri ≥ 48, `sabit_oge_uyari` boş olmalı. Kırmızı alan ürünün giremeyeceği yer, yeşil ürün kenarı, sarı güvenli alan.
      - Renk kontrolü: komut "ürün rengi nötrlendi: LAB b X -> Y" yazar; Y ürün fotoğrafına yakın olmalı (packshot ≈ -1, kabul ≈ -5'e kadar). Çıktıda ürünü packshot ile yan yana gözle karşılaştır: beyaz altın nötr gümüş-beyaz, pırlantalar renksiz, rose gold kalpler sıcak, gravürdeki mavi taş mavi, yüzüğün iç boşluğundaki zemin lacivert (griye dönmemiş).
      - **Renkli taş (safir, zümrüt, yakut):** önce bir kez çalıştır, `_isilti_kontrol.jpg` üzerinde taşın dekupe pikselindeki merkezini ve yarıçapını oku, sonra `is.json` içine `"renkli_tas": "x,y,yarıçap"` (veya `--renkli-tas`) yazıp yeniden çalıştır. O bölgenin rengi nötrlenmez; metal ve pırlantalar yine nötrlenir. Sonucu packshot ile yan yana kontrol et.
      - Işıltı kontrolü: `<sahne_dir>/_isilti_kontrol.jpg` aç. Kırmızı daire orta taşın, yeşiller omuz taşlarının tam ortasında olmalı (tırnak boncuğu veya metal üstünde değil). Omuzda taş yoksa (ör. metal boncuk) ışıltı halo taşlarına konur. Renkli taşın (safir vb.) üstüne ışıltı konmaz — beyaz yıldız "yıldız safir" gibi okunur; ilk nokta bir halo pırlantasıdır. Değilse dekupe pikselinde elle ver ve yeniden çalıştır: `--isilti-elle "x,y,çap;x,y,çap;..."` (ilk nokta orta taş, çap = taş çapı; ör. 0,15 ct Tektaş: `515,92,185;180,220,42;310,182,42;695,170,42;822,215,42`).
   7. Çıktı: `python is_isle.py --sablon <şablon> --data is.json --sahne <sahne_dir> --video --cikti <dir> --ad BD_<kod>_yuzuk`. Kilit bozulmuşsa komut üretmez (bkz. bölüm 5).
   8. Panoyu ve videoyu kontrol et (ışıltı tepe anlarından kare al: 0,9 sn orta taş, 2,0 / 3,1 / 4,2 sn omuz taşları); çıktıları asset olarak yükle, işi `hazir` yap. Master'ın Higgsfield job id'sini `mesaj` veya `ek` alanına yaz (fiyat değişiminde kredi harcamadan yeniden çıktı alınır).
5. **Higgsfield motoru (her şablon):** üretimden önce kredi maliyetini (get_cost) bildir; Sahip onaylamadan başlatma. get_cost görsel başına maliyeti verir.

## 5. Kilit (asıl şablon)
- Şablon JSON'undaki `kilit` bloğu: görünümü belirleyen her dosyanın sha256'sı (motor scriptleri dahil `yerlesim.py`, şablonun kendisi, fontlar, logo/rozet/kutu ve kutu varyantları (`asset_secimi`), jingle) + altın referans: 0,15 ct Tektaş'ın kilit anındaki 3 statiği ve video ışıltı kareleri (`brands/blue-diamond/kilit/ekim26_yuzuk/`), onları üreten girdiler (Higgsfield master job `663008ae-f1a2-47a6-ae33-a673fd0e6a42`, ışıltı noktaları, fiyat verisi).
- `is_isle.py` her çalışmada kilidi kontrol eder; kilitten sonra değişen dosya varsa üretmez ve hangi dosyanın değiştiğini yazar.
- Motor dosyası değiştiyse: `python kilit.py dogrula --sablon brands/blue-diamond/sablon_ekim26_yuzuk.json`. Referansı baştan üretip altın çıktılarla karşılaştırır. Birebir aynıysa `--imzala` ile kilit yeniden imzalanır (görünüm değişmedi). Farklıysa imza atılmaz.
- Görünümü değiştiren her şey (istem, renk, yansıma, yerleşim kuralı, ışıltı, video, font, metin) önce/sonra gösterilip Sahip onayıyla yapılır; onaydan sonra `yuzuk_ai_sablon_kur.py --kilidi-ac` + `kilit.py kur` ile kilit yeniden kurulur. `yuzuk_ai_sablon_kur.py` kilitli şablonun üstüne bayraksız yazmaz.
- Kilit doğrulaması kredi harcamaz (master Higgsfield'dan URL ile indirilir).
- 17 Eki 2026: yerleşim kuralı eklendi, kilit yeniden kuruldu; referans görünüm birebir aynı kaldı.
- 17 Eki 2026 (2): Sahip onayıyla kırmızı kutu işe göre seçilebilir oldu (`asset_secimi`, `kirmizi_kutu`: son90 varsayılan | son10) ve renkli taş koruması eklendi; varsayılanlarda çıktı altın referansla birebir aynı, kilit yeniden imzalandı.

## 6. Ürün yerleşimi (Sahip, 17 Eki 2026: "sadece ürün boyutlandırması ve konumu değişecek. diğer assetler yerli yerinde.")
- Sabit öğeler (başlık, 3 taksit rozeti, kırmızı kutu, fiyat satırı, logo) hiç oynamaz. Yalnız ürünün ölçeği ve konumu hesaplanır (`yerlesim.py`).
- **Nefes payı:** ürün (maskesi, kutusu değil) her sabit öğeden en az 48 px (`nefes_payi_px`) uzakta. Sabit öğeler o işin gerçek metin katmanından ölçülür: uzun ürün adı veya 6 haneli fiyat genişlediğinde pay ona göre korunur.
- **Güvenli alan** (`guvenli_alan`): 9:16 Meta safe zone `[65, 270, 1015, 1248]` (üst 270, alt 672, yan 65); 1:1 ve 4:5 kenardan 40 px. Ürün tamamen içinde kalır. 9:16'da sabit öğe safe zone dışına taşarsa (ör. çok uzun ürün adı) yerinden oynatılmaz, `sabit_oge_uyari` ile raporlanır.
- **Sıra:** hedef = şablonun ürün alanı kuralı (cx 535'e ortalı, tabana oturan, yükseklik = 0,88 × alan, genişlik ≤ max_w). Kurala uymazsa: 1) ortada kalarak en çok %20 küçült, 2) dikey kaydır (±60 px), 3) daha da küçült. Ürün başlık ve fiyatla aynı orta eksende kalır; yatay kaydırma yalnız işte istenirse.
- **İşe özel ayar** (`is.json`): `"yerlesim": {"hepsi": {"olcek": 1.1}, "9x16": {"dy": -20}}`; `dx` ve `"yatay_serbest": true` da verilebilir. Kurallar yine uygulanır (ör. %30 büyütme isteği payları korumak için sınırlanır).
- **İç boşluk:** ISNet yüzüğün içinden görünen zemini ürün sayarsa (ayakta/önden açılarda) boşluk ürün maskesinden çıkarılır; aksi halde renk nötrleme o zemini griye çevirirdi.

## 7. Kurallar
- Ekim 26 ve Hero (kod motoru): ürün AI ile yeniden çizilmez; yalnızca gerçek packshot dekupe edilir.
- Ekim 26 · Yüzük: ürün packshot referansıyla AI'da yeniden çizilir; her üretim ürün fotoğrafıyla karşılaştırılır, ürünü olduğundan farklı gösteren çıktı (büyük taş, eksik/fazla taş, farklı tırnak, farklı renk) kullanılmaz.
- Ürün rengi gerçek ürünle aynı olur (Sahip, 17 Eki 2026: "ürünün rengini mavi yapmışsın"): lacivert stüdyo ışığı ürünü maviye boyamaz. İstem nötr beyaz ana ışık ister; `ai_sahne_hazirla.py` üründeki mavi ışık rengini %20'sine indirir (`renk_kalan` 0,2), mor/pembe kaymayı alır, sıcak renklere ve küçük renkli taşlara dokunmaz; büyük renkli taş `renkli_tas` ile korunur. Mavi yalnız zeminde (ve safir taşın kendisinde).
- **Fiyat iddiası ürün sayfasıyla aynı olur (Sahip, 17 Eki 2026):** kırmızı kutu "Son 90 Günün En Düşük Fiyatı" yalnız sitede o rozet varken; "Son 10 Günün" rozetli üründe `son10` kutusu. Kutu boyu, rengi, konumu aynı; yalnız rakam değişir (`firsat/kutu10_*.png`, `firsat/kutu_son10_yap.py`). Eski fiyat güncelden büyük değilse gösterilmez.
- 9:16'da tüm kompozisyon Meta safe zone için 60 px yukarıda.
- 9:16'da arka plan safe zone dahil en alta kadar devam eder; düz renk dolgu kullanılmaz (Sahip, 15 Eki 2026). Ekim 26'da zemin 1980 px üretilir (`firsat_alt_uzat.py`), 60 px kaydırmada kırpılır.
- 9:16 logo 432 px genişlik (fiyat satırına oranı 4:5 ile aynı), alt kenarı safe zone sınırında (Sahip: "diğerlerindeki gibi olsun").
- 3 taksit rozeti ve diğer tüm sabit öğelerle ürün arasında en az 48 px nefes payı (Sahip, 15 ve 17 Eki 2026). Rozet konumu sabit; çakışırsa ürün küçülür veya dikey kayar, rozet yer değiştirmez.
- Videoda titreme olmaz; ışıltı yalnız ürünün doğru yerlerinde (Sahip, 16 Eki 2026):
  - Ekim 26 · Yüzük: kamera sabit (`video_hareket: sabit`), zemin ve metinler piksel piksel değişmez; yaklaşma ve ışık süpürmesi yok.
  - Işıltı yalnız taşlarda: orta taş 3,3 sn arayla parlar (taşın kendisi aydınlanır + yıldız), omuz taşları sırayla tek tek; yumuşak çan eğrisi, yanıp sönme yok. Yıldız sabit öğelerin üstüne taşmaz (boyu otomatik sınırlanır).
  - Ara video kayıpsız RGB; tek kayıplı kodlama `compose_video.py`'de (crf 16, tek GOP, BT.709 dönüşüm + etiket) — video rengi statikle aynı.
  - Ekim 26 ve Hero hâlâ yavaş yaklaşma kullanır (alt-piksel hassas, 2x kaynaktan).
- Ürün yansıması belirgin olmaz (Sahip, 16 Eki 2026): temas noktasında net, aşağı doğru bulanıklaşıp kaybolur (`yansima` 0,30, `bulanik` 0,05).
- Fontlar yer tutucu (OFL); gerçek BD fontları gelince `firsat_sablon_kur.py` ve `kalibre.py` yeniden çalıştırılır, ardından `yuzuk_ai_sablon_kur.py` — bu bir görünüm değişikliğidir, kilit kuralı geçerli. Kırmızı kutu varyantı (`kutu_son10_yap.py`) yeni kutudan yeniden türetilir.

## 8. Hero ürünler (17 Eki 2026)
- Mevcut: 0,15 ct Tektaş (9500192734) — sitede "Son 90 Günün" rozeti.
- Yeni 4 hero (GA4 ürün performansı + site kontrolü ile seçildi; Sahip onayladı): 0,15 ct Baget (9500216632), 1,00 ct Topaz (9500178646), 0,43 ct Oval Tektaş beyaz (9500306903), 0,45 ct Safir (9500320101). Dördünde de sitede "Son 10 Günün" rozeti → `kirmizi_kutu: son10`.
- Yedek: 0,57 ct Baget (9500192717), 0,40 ct Prenses beyaz (9500167653).
- Analiz verisi: `brands/blue-diamond/hero_analiz/` (GA4 90/30 gün ve haftalık, site kontrolü). İş dosyaları ve Higgsfield referansları: `urunler/<kod>/is_yuzuk/`.
- Baget ürünlerde sitede beyaz zemin packshot yok (yalnız elde çekim); üretim bu fotoğraflarla yapılır, baget dizilimi özellikle kontrol edilir. Müşteriden packshot gelirse referans değiştirilir.

## 9. Zemin kütüphanesi (17 Eki 2026)
- Sahip: "bu renk skalasını kullanarak, göz yormayan, premium arkaplanlar çalışalım. saten olabilir. daha farklı ışık hareketleri olabilir. 4-5 adet tüm ürünlerde kullanabileceğimiz arkaplan çıkart." Ardından: "saten için farklı varyasyonlar dene" → akışkan dalga + perde/zemin. Son karar: "bunların hepsini kaydet. arkaplan seçmek istediğimizde kullanabiliyor olalım. şuan ana şablonumuzu değiştirme şimdilik."
- **Ana şablon (Ekim 26 · Yüzük) değişmedi**; zeminler hiçbir şablona bağlı değil.
- Kayıt yeri: artifact db `zeminler/{id}` (7 kayıt: ad, aciklama, kod, master / kucuk / onizleme asset id, higgsfield_job, istem, renk_skalasi, sira). Kreatif Masası'nda başlıktaki **Zeminler** düğmesi kütüphaneyi açar: boş zemin / ürünle ön izleme, PNG indirme.
- Zeminler: `z1_saten_dalga`, `z2_spot`, `z3_pencere_isigi`, `z4_ipek_kontra`, `z5_kostik` (su yansıması), `s3_akiskan_dalga`, `s4_perde_zemin`. Hepsi 9:16 2160×3840, ürünsüz.
- Renk skalası Ekim 26 · Yüzük master'ından ölçüldü: #00081d (en koyu), #001236, #011f5f, #03276e (en açık). İstemler: `brands/blue-diamond/zemin_calisma/istemler.json`, `istemler_saten.json` (db'de de `istem` alanında).
- Master PNG'ler kitte yok (boyut): gerekince `Artifact read` (path = `master` asset id) veya Higgsfield URL'si (`zemin_calisma/master/joblar.json`) ile indirilip `zemin_calisma/master/<kod>.png` olarak konur. Ön izleme: `python zemin_calisma/onizleme.py --urun <kod> --format 4x5 --cikti onizleme --zeminler <kod,...>` (AI sahnedeki ürün + temas gölgesi + metin katmanı; karar içindir, üretim hattı değildir).
- Bir işte kullanılacaksa (Sahip ister veya revize notunda zemin adı geçerse): Ekim 26 (kod şablonu) için zemin, şablonun ürün alanına hizalanarak 1:1 / 4:5 / 9:16 plakalara kırpılır (ürün bölgesi zeminin üstten ~%42'si); 9:16 için 1980 px uzatma. Asıl şablonda kullanmak görünüm değişikliğidir: önce/sonra + Sahip onayı.
- Notlar: Perde + zemin'de zemin çizgisi ürünün altına hizalanmalı (kırpım yukarı); Akışkan dalga'da fiyat/logo bandı hafif koyulaştırılmalı.
- `sablonlar` kaydına `zemin_secimi: true` eklenen şablonda yeni iş formunda "Zemin" seçimi çıkar (`ek.zemin` = zemin kodu). Şu an hiçbir şablonda açık değil.

## 10. Bilinen sınırlar
- BiRefNet dekupe bu ortamın bellek sınırını aşıyor; `is_isle.py` ve `ai_sahne_hazirla.py` ISNet kullanır.
- Otomatik ışıltı tespiti yaklaşık (AI sahnede orta taş merkezi ve omuz taşları bazen tırnak boncuklarına kayar); her üründe `_isilti_kontrol.jpg` kontrol edilir, gerekirse `--isilti-elle`. Kod şablonlarında `is.json` içinde `isilti: [[fx, fy, boyut], ...]`.
- Renk nötrleme yalnız küçük, toplu mavi lekeleri kendiliğinden korur; büyük renkli taşlarda bölge `renkli_tas` ile elle verilir.
- İç boşluk temizliği bazı açılarda boşluğun bir kısmını bırakabilir (açık tonlu bokeh); `_yerlesim_kontrol.jpg` ve çıktıda iç boşluğun rengi kontrol edilir.
- Asıl şablonun istemi yüzük içindir (yatık yüzük açısı); kolye, küpe, bileklik için aynı görünümde kategori açısı ayrıca denenip onaylanmalı.
- Higgsfield modeli ürünü kadrajda istenenden büyük çizer; `ai_sahne_hazirla.py` zemini yerelde genişletir. Higgsfield outpaint aynı oranda kadrajı genişletmiyor (yalnız çözünürlüğü düşürüyor) — kullanılmaz.
- "Tam yukarıdan" (90°) istemi model tarafından yaklaşık 60–70° olarak çiziliyor.
- Kuyruk otomatik tetiklenmez; Sahip'in sohbette komutu yazması gerekir.

## 11. Zen Pırlanta ve D Diamond (17 Eki 2026)
Sahip: "blue diamond için bunları kilitledik. aynısını zen pırlanta ve d diamond için de yapmamız gerekiyor." Sıra: önce Zen, sonra DD. Referans: Meta'da yayındaki Ekim 26 hero finalleri. PSD yok, şablonlar finallerden ölçüldü.

**Durum: iki markada da "Ekim 26 · Yüzük" şablonu kilitli** (Sahip: "tamam bunları kaydet. her marka için son yaptıkların süper").

| | Zen Pırlanta | D Diamond |
|---|---|---|
| Kod şablonu (metin katmanı) | `brands/zen-pirlanta/sablon_ekim26.json` | `brands/d-diamond/sablon_ekim26.json` |
| AI şablonu (kilitli) | `brands/zen-pirlanta/sablon_ekim26_yuzuk.json` | `brands/d-diamond/sablon_ekim26_yuzuk.json` |
| Font | Zona Pro (Regular-TR yamalı: Ş ş ı İ; Ğ ğ yok) | Aviano Sans (başlık 1. satır Bold + kontur) |
| Görünüm | Bordo saten, kaide yok, yüzük havada, önden hafif yukarıdan | Şampanya-altın parlak yüzey, ışık desenleri; Ekim 26 0,50 yüzüğünün yandan açısı |
| Rozet / kutu | 16 dişli mühür: `son90` / `son30` / `rozetsiz` | Beyaz hap kutusu: `son90` / `son30` / `rozetsiz` |
| Kilit referansı | 3001692055 · 0,70 Hera Tektaş | 2800091319 · 0,50 Tektaş |
| Stil referansı (Higgsfield media) | `df25fdc0-6d52-4a7f-9376-92cf14b39620` | `4e76bce5-90e8-4685-a29a-bc8246df4e62` |

- **Rozet zorunlu seçim, varsayılan yok:** ürün sayfalarında bu rozet görünmüyor; her işte Sahip seçer (`is.json` → `rozet`). Seçilmezse iş üretilmez. DD'de eski fiyat sitede görünmüyor: brief'ten verilir, yoksa yalnız güncel fiyat ortalanır.
- Metin: ürün adı siteden, Türkçe büyük harf otomatik (CSS uppercase kullanılmaz). Zen'de "0,70 Karat" ilk satır, kalanı ikinci satır; slogan "Şimdi Çok Avantajlı", fiyat "XX TL yerine" + kırmızı alt çizgili kalın fiyat. DD'de başlık "Işıltısı Büyük, / Fiyatı Şimdi Daha Özel" (işte değiştirilebilir), fiyat üstü çizili eski + kalın güncel.
- 9:16 düzeltmeleri (Meta güvenli alan): Zen metin bloğu +20 px, DD +30 px; logo 4 px yukarı. DD finallerindeki ortalama kaymaları (4:5 blok 10–11 px sol, 1:1 başlık 8 px sağ) 540'a ortalandı.

**Zen kararları**
- "zende ise alttaki kahverengi standı kaldır. onu istemiyoruz." → istemde kaide yok; pilotta kaide kredisiz silindi (`kaynak/kaidesiz.py`: sıcak renkli kaide maskesi + LaMa, bandın altındaki bej yansıma nötrlendi).
- "zen arkaplan rengini %15 kadar aç çok koyu olmuş" → `kaynak/zemin_ac.py` (doğrusal ışıkta kazanç 2,4, yalnız koyu zemin; yüzük, yazı, rozet korunur). İstem: "rich deep burgundy satin … top of the frame dark burgundy (not pure black)". Yeni AI üretimi yine koyu gelirse aynı script çıktıya uygulanır.
- `uretim.ai.hazirla.kaide_lab_b: 8`: model yine kaide çizerse sıcak renkli bölge üründen sayılmaz (`ai_sahne_hazirla.py`, şablon ayarı; BD'de kapalı).
- Kilit master'ı: Higgsfield `c41dff8a-1772-4863-ae38-152746ff82ff` (v1) + kaide silme + zemin açma; dosya `brands/zen-pirlanta/kilit/ekim26_yuzuk/master.png`. Işıltı: `470,165,230;232,548,32;545,118,45`.

**DD kararları**
- "050 karat için yaptığın süper olmuş onu kilitle, arkaplanı diğer 1karat pırlanta topaz yüzük arkaplanı yap sadece" ve "o açıyı kullanma" → kilit sahnesi `kaynak/kilit_zemin.py`: topaz pilotunun (Higgsfield `df3fcad2-ce0d-401c-8dd1-d96e4bd8d14a`) yüzüğü ve yansıması LaMa ile silindi (`firsat/zemin_ai_master.png`), Ekim 26 ajans görselindeki 0,50 yüzük aynı açı ve boyla yerleştirildi (yumuşak gölge + hafif yansıma). Dosya `brands/d-diamond/kilit/ekim26_yuzuk/master.png`. Işıltı: `415,155,170;470,118,38;372,200,38`.
- Yeni ürünlerde istem 0,50 yüzüğünün açısını ister (yandan ~60°, dik duran yüzük), stil referansı kilit sahnesi.
- Ekim 26 görselindeki 0,50 yüzük sitedeki 2800091319 ürünü değil (sitede 6 tırnak). Kilit görseli tasarım referansıdır; o ürünün reklamında kendi fotoğrafı kullanılır.
- 1,00 ct Topaz (2800011834) pilotu: açısı reddedildi. Ürün tarifi düzeltildi (ana taş çapraz fasetli, basamak kesim değil; omuzda çok küçük boncuklu taşlar). Bu üründe 0,50 açısında packshot yok; yeni açıyla üretim isteği hazır (`urunler/2800011834/is_yuzuk/higgsfield_params.json`, 2 varyant 8,5 kredi), onay bekliyor.

**Kilit ve doğrulama**
- Motor değişikliği sonrası üç markada da: `python kilit.py dogrula --sablon brands/<marka>/sablon_ekim26_yuzuk.json` (BD, Zen, DD: 17 Eki 2026'da birebir aynı).
- Zen ve DD kilit master'ları yerel dosyadır (`file://` adresi): kitle birlikte saklanır.

**Hero ürünler** (GA4 + site; `brands/<marka>/hero_analiz/oneri.json`)
- Zen: 0,53 Oval (3001580250), 0,32 Lotus (3002011095), 0,70 Tiara (3001644788), 2,55 Blue Topaz (3001119517). Yedek: 0,50 Hera (3001634168), 0,44 Safir (3000954698).
- DD: 0,50 Lotus Tektaş (2800046258), 0,45 Oval (2800072318), 0,50 Tektaş (2800091319), 0,15 Baget (2800014999). Yedek: 0,30 Tektaş (2800095750), 1,00 Oval (2800106112).
- Üretim her ürün için maliyet onayıyla (4,25 kredi / görsel).

**Zemin kütüphanesi**
- Sahip: "zemin kütüphanesi için yeniden üretmek yerine renk değişikliği daha iyi olmaz mıydı?" → BD'nin 7 zemini marka renk rampasıyla boyandı (kredisiz): `python zemin_renk/marka_zemin.py --marka zen|dd` (Zen yatay ayna, DD ayna + %6 yakınlaştırma; BD master'ları gerekir). Ön izleme: `zemin_renk/onizle.py`.
- Seçili 6'lı set (z4 ipek kontra yedek): `brands/<marka>/zemin_calisma/istemler.json` → `secili`.

**Açık işler**
- Kreatif Masası: marka seçici, Zen/DD `sablonlar` kayıtları (rozet alanı zorunlu, varsayılan yok), `zeminler` kayıtlarına marka alanı.

## 12. Diamond Generator — linkten ZIP'e (17 Eki 2026)
Sahip: "ben sana sadece ürün url atıcam sen oradan içerikleri scrape edip hero kreatifi haline getir. higgsfield kullanabilirsin ama bana ne kadar kredi tutacağını sor ve onay al. içerikleri ürettikten sonra tüm boyutları statik ve video olarak dosyala ve ziple. tek tıkla indirebileyim."
- Giriş: artifact'te **Yeni iş** (yalnız ürün linki + rozet / eski fiyat) veya sohbette link. Sohbette gelen link için işi Claude açar (`surum: 2`, `durum: link`).
- Marka: alan adı → `sablonlar` içinde `asil` ve `alan_adi` eşleşen şablon. Tanınmayan alan adında iş açılmaz.
1. **Oku:** `python urun_oku.py <url>` → `brands/<marka>/urunler/<kod>/is_yuzuk/urun.json` + `packshot/`. Zen ve DD doğrudan okunur; BD bu ortamdan 403 verir: sayfayı tarayıcıda aç, HTML'i kaydet, `--html <dosya>`. Okunanlar: h1 başlık, kod (URL'deki 8+ hane), fiyat (schema.org Offer), eski fiyat (h1'den sonraki ilk üstü çizili fiyat; yoksa boş), koda ait tam boy görseller (`/resim/urun/` ve BD `/resim/urun_yeni/`).
   - Kreatifteki ad: BD `{ct} ct {tip}` (bölüm 4); Zen/DD koleksiyon adı çıkarılmış h1 (ör. "0,70 Karat Hera Tektaş Pırlanta Yüzük" → "0,70 Karat Tektaş Pırlanta Yüzük").
   - Rozet sitede görünmüyorsa işteki `ek.rozet` / `ek.kirmizi_kutu` seçimi kullanılır; boşsa Sahip'e sor.
2. **Hazırla:** packshot'ları Higgsfield'a yükle (`media_upload` → curl PUT → `media_confirm`), tarifi yaz, `ai_istem.py --sablon brands/<marka>/sablon_ekim26_yuzuk.json` ile params üret.
3. **Kredi:** `get_cost` → işe `urun`, `gorseller`, `kredi` yaz, `durum: onay`. Sohbette tutarı ve bakiyeyi bildir. Onay sayfadan (Onayla ve üret → `uretilecek`) ya da sohbetten gelir; onay yoksa üretme.
4. **Üret:** master → ürün kontrolü (bölüm 4.4.5) → `ai_sahne_hazirla.py` → `is_isle.py --sahne <dir> --video --cikti <dir> --ad <ONEK>_<kod>_yuzuk` (BD, ZEN, DD). Zen: kaide çizilirse `kaide_lab_b` ayıklar; zemin kilit görselinden belirgin koyuysa `brands/zen-pirlanta/kaynak/zemin_ac.py --kaynak <hazirla çıktısı> --cikti <dir>` (kazanç 2,4), sonra hazirla'yı açılmış master ile yeniden çalıştır.
5. **Paketle:** `python paketle.py --cikti <dir> --ad <ONEK>_<kod>_yuzuk --onek <ONEK> --kod <kod>` → `<ONEK>_<kod>.zip` (klasörler `statik/`, `video/`; dosyalar `<ONEK>_<kod>_<fmt>.png|mp4`; `eksik` boş olmalı).
6. **Teslim:** 6 dosyayı asset yükle; `ciktilar` [{format, tur, id, dosya}] + `zip_ad` yaz, `durum: hazir`. ZIP dosyası asset olarak yüklenemiyorsa `zip` boş kalır; sayfadaki **ZIP indir** dosyaları tarayıcıda aynı klasör yapısıyla paketler.
- Revize: notu uygula; fiyat/ad değişikliğinde master yeniden kullanılır (kredisiz), sahne değişikliği yeni kredi onayı ister.
- Örnek işler: `isler/ornek-bd-9500192734`, `ornek-zen-3001692055`, `ornek-dd-2800091319` (kilit referansları, ZIP denemesi için).
- Zeminler sekmesi marka seçmeli: Zen ve DD zeminleri BD zeminlerinin marka renk rampasına boyanmış halleri (`zemin_renk/marka_zemin.py`); BD'ye saten dalga B (ağır saten), C (ince ipek), D (katmanlı) eklendi (sira 8–10, hiçbir şablona bağlı değil).
- **Kolye (taslak, 18 Eki 2026):** sablonlar `bd-ekim-26-kolye` (asıl değil, kilitsiz; metin katmanı ve sahne motoru Ekim 26 · Yüzük ile aynı dosya). BD sitesinde kolyelerin yalnız model/elde fotoğrafı var; Higgsfield istemi `urunler/<kod>/is_kolye/higgsfield_params.json` (kolye satene serili, zincir yumuşak alçak oval halka, kolye ucu ortada, stil referansı yüzük sahnesi). Başlık `urun_ct` + `urun_adi` (ör. "Pırlanta" + "Kalp Kolye").
  - Sarkan parçalı kolyede (hayat ağacı damlaları) otomatik temas çizgisi daire altında kalır, damlalar yansıma sayılıp kararır: `--taban-y <maske altı> --yansima 1.0 --bulanik 0`.
  - Işıltı yalnız taşta: `--isilti-elle` tek nokta (`is_kolye/isilti_elle.txt`).
  - `ai_sahne_hazirla.py` zemin genişletmesi artık ürünü silinmiş kopyadan aynalar (kenara yakın zincirin hayalet kopyası çıkıyordu); üç kilit doğrulandı, birebir aynı, yeniden imzalandı.

