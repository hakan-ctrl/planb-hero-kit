# BD Blue Friday 12-27 Kasım hero — reçete eki (bkz. kasim-1-11-packshot.md)

## Ürün seçimi (13 Kas 2026)
- Kaynak: "Oval Pırlanta Tektaş Yüzükler Blue Friday" xlsx (53 oval tektaş) + "blue-black-friday-yeni-liste" PDF (24 ürün). Seçim GA4 ürün performansı (son 90 gün), Google Ads shopping ürün verisi ve Meta kategori reklam sonuçlarıyla yapıldı. Sahip 4 ürünü onayladı.
- Stok kodu → site UID eşlemesi: Meta kataloğunda (`871856070351822`) image_url stok kodunu içerir; `retailer_id` = site UID = GA4 itemId = Ads ürün ID.

| Ürün | Kod / UID | Site fiyatı | GA4 90g |
|---|---|---|---|
| 0,50 ct Oval Tektaş Yüzük | 9500306910 / 5860 | 57.990 → 52.990 | 26.313 görüntüleme, 17 satış, 885 bin TL |
| 0,40 ct Prenses Tektaş Yüzük | 9500167653 / 4046 | 39.990 → 34.990 | 14.473, 12 satış, 446 bin TL |
| 0,41 ct Baget Yüzük | 9500242355 / 4994 | 55.990 → 52.990 | 9.493, 12 satış, 629 bin TL |
| 0,45 ct Safir Bileklik | 9500320094 / 3910 | 21.990 → 16.990 (PDF 17.990; site esas) | 3.830, 14 satış, 253 bin TL |

- Sitede dördünde de "SON 30 GÜNÜN EN DÜŞÜK FİYATI" rozeti.

## Üretim
- Kırmızı kutu "Son 30 Günün…": `firsat/kutu_son30_yap.py` → `kutu30_*.png`. '9' yerine '3', '9'un ortasına oturur, satır kaymaz.
- Higgsfield: her ürüne 2 GPT Image 2.5 (8,5 kr/ürün) + 2 Nano Banana Pro (4 kr/ürün), toplam 50 kredi. Seçilen masterlar (job): Oval Nano B `1dec8524-d5a3-4c7d-934b-5ad4912ba132`, Prenses GPT A `e3da6fa4-fbbe-4a62-a558-e4aeac323174`, Baget GPT A `ad4a2085-6d7c-41a9-b28c-5b939db709fe`, Bileklik Nano A `910912e5-abc8-4e25-9226-81aa8df74b30`. Seçim sayfası: (eski artifact linki kaldırıldı)
- Referans görseller site packshot'larından tarayıcıyla Higgsfield'a yüklendi (site ve CDN konteynerden 403). Stil referansı kilit master'ı `663008ae-…`.
- Bileklik yüzük sahnesinde yatar halde; istem kamera/kompozisyon bölümü bilekliğe uyarlandı. `URUN_TUM=1`, `renkli_tas: 690,355,115`, `yerlesim.hepsi.olcek 1.3`.
- Oval'da `--renk-kalan 0.6`: varsayılan 0,3'te iç bant kenarındaki gölge lekeli koyulaşıyordu.
- Işıltı noktaları elle (`--isilti-elle`), iş dosyaları `urunler/<kod>/is_bf/`.

## Rozet — güncel: Muhteşem Kasım (v2, 16 Kas 2026)
- Sahip'in gönderdiği "BLUE FRIDAY / MUHTEŞEM / KASIM FIRSATLARI / bluediamond.com.tr" rozeti (8000x4025, beyaz zemin). Beyaz MUHTEŞEM plakası ve bluediamond.com.tr kapsülü zeminle aynı renk olduğu için geometriyle (plaka çokgeni, -7,7° döndürülmüş kapsül) şeffaflandı: `firsat/bf_badge_muhtesem_kasim_full.png`, kullanım boyu `firsat/bf_badge.png`.
- Sahip: rozet üstte değil, "Peşin fiyatına 3 taksit" rozetinin tam karşısında (sol); 3 taksit rozeti yerinde kalır. Nefes paylarına dikkat.
- Şablon: `sablon_bf1227c_yuzuk.json` (Ekim 26 · Yüzük kilitsiz kopyası + son30 kutu + `bf_badge` slotu). Rozet merkezi 3 taksit rozetinin dikey eksene göre aynası; sol kenar güvenli alan sınırında (1x1/4x5 40 px, 9x16 65 px). Kutular: 1x1 [40,251,217,122], 4x5 [40,352,265,149], 9x16 [65,520,271,153]. Üründen kaçınma çemberi yarı köşegen + 40 px; ürün–rozet boşluğu tüm işlerde ≥ 50 px.
- Denenip bırakılanlar: rozeti en üste koyup başlığı aşağı itmek (`sablon_bf1227b_yuzuk.json`; ürün %10–30 küçülüyordu); ajans setlerinden ayrılan gümüş 12-27 Kasım kurdelesi (`badge_1227.py`, v1 teslimde kullanıldı).

## Teslim
- Teslim sayfası: (eski artifact linki kaldırıldı) (v2 ile güncellendi). Önizleme: (eski artifact linki kaldırıldı)
- ZIP: `BD_BlueFriday_12-27Kasim_Hero_v2_2026-11-16.zip` (ürün klasörü > statik/ + video/, 24 dosya). v1: `BD_BlueFriday_12-27Kasim_Hero_2026-11-13.zip` (gümüş kurdele).

