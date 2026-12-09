# Kasım 2026 · Higgsfield istem rehberi

Kaynak: ajansın PROMPT.docx metni (marka paketlerinde). `kasim2026_istem.py` bu metni okur, yalnız aşağıdaki üç yeri değiştirir; geri kalanı ajansın sözüdür.

| Değişen yer | Neden |
|---|---|
| Referans hiyerarşisi: ürünün tüm site açıları, en sonda marka zemini | Model ürünü 3B anlar; packshot açısını kopyalamaz |
| Tuval: 9:16, ürün kadraj genişliğinin ~%55'i | 1:1, 4:5, 9:16 tek master'dan kırpılır |
| KAMERA AÇISI + SİMETRİ bloğu (ürün grubuna göre) | Ajans örneklerindeki açı; simetri zorunlu (Sahip, 26 Kas) |

## Kullanım
```
python kasim2026_istem.py --marka bd|zen|dd --zemin ref|beyaz --grup yuzuk|kolye|kupe|bileklik --not "<ürüne özel düzeltme, İngilizce>" --cikti istem.txt
```
- Model: **GPT Image 2**, quality high, resolution 4k, aspect 9:16 (12 kredi/görsel). Nano Banana Pro denendi: DD'de açıyı ve bandı değiştirdi, ışıltıda gökkuşağı yaptı; kullanılmıyor.
- Referans sırası: önden en iyi packshot ilk, diğer açılar, en sonda zemin (DD B beyaz: zemin görseli yok).
- Zeminler Higgsfield'da: BD `04d0e97d-…`, Zen `a183f9ad-…`, DD A `2e30b9fb-…`.

## Ürün grupları
- **Yüzük (en çok satan, ayrıntılı blok):** yüzük ~45° geriye yatık, baş ve taş siluetin tepesinde, kameraya dönük; kamera tam önden ~20-25° yukarıda; bant altta yatay elips, iç bant gravürü düz okunur; omuzlar ayna simetrik. Yandan profil, üç çeyrek, yatık (flat lay) ve üstten açı yasak.
- **Kolye:** uç kameraya dönük, zincir simetrik V ile kadraj tepesinden çıkar.
- **Küpe:** çift yan yana, ayna simetrik, aynı yükseklikte.
- **Bileklik:** yüzeyde kapalı yatay oval, ana taş önde ortada.

## Ürüne özel not (`--not`), her üretimde yazılır
Taş sayısı/kesimi/rengi, tırnak sayısı ve şekli, omuz taşları (iki tarafta eşit sayı), bant profili, iç gravür metni ve konumu, metal rengi ("white gold stays neutral silver-white, never blue-tinted"). Renkli taşta taşın rengi açıkça yazılır. Notlar istemin 7. bölümüne girer ve önceki her şeyi geçersiz kılar.

## Kontrol
Master'ı packshot ile 2x büyütüp karşılaştır: taş boyu, tırnak, omuz taşı sayısı, gravür, metal rengi; simetri (dikey eksen görüntü ortasında). Açı tutmazsa önce `--not` ile düzelt, sonra yeniden üret.

## Geçmiş (26 Kas, örnek ürünler)
- Tur 1 (packshot açısı): 64 kredi. Tur 2 (açı tarifi, çok açılı referans): 64 kredi; Zen ve DD GPT uygun, BD yandan profil çıktı.
- BD tur 3 (simetri + ürün notu, 2 varyant): 24 kredi; simetrik önden, ama yüzük yatık. Yüzük bloğuna "~45° geriye yatık, baş tepede" eklendi.

## 8 Ara 2026 · Zen yeniden üretim dersleri
- **Işık kilidi (Zen):** istem, ürünün arkasına hale/ışık hüzmesi koymayı yasaklar; tek güçlü ışık zeminin sağ üst hüzmesi. Eski üretimlerde AI ürünün arkasına beyaz hale koyuyordu.
- **Ürün sadakati (üç marka):** istem, model bitirmeden ürünü taş taş packshot ile karşılaştırmasını ister.
- **Zemin rengi:** `kasim2026_sahne.py` net plaka renk düzeltmesini ürün + yansıma bölgesi dışından ölçer (renkli taş zemini soğuk griye çekiyordu).
- **Elle ürün kutusu:** `kasim2026_sahne.py --kutu x0,y0,x1,y1` (master px). Kolyede yalnız pendant (bail üstü → alt uç; zincir kadraj dışına çıkar), küpede çift, bileklikte tüm halka. Otomatik maske bunlarda yanlış kutu buluyor; `_kontrol.jpg` ile doğrula.
- **Kampanya alanları (is.json):** `"iddia": "ozel", "iddia_metni": "Net %50 İndirim"`, `"rozet": "yeni_yil"` (brands/zen-pirlanta/kampanya/yeni_yil/), `"eski_fiyat": 46000, "fiyat_satiri": "eski_cizili_yeni_buyuk"`. Ürün rozetten en az 50 px uzak durur.
- **Zemin modu (detay, varsayılan):** `kasim2026_sahne.py` zeminin tamamını marka zemininden alır; AI sahnesinden yalnız ürün (maske) ve yerel detay (yansıma, ışıltı, temas gölgesi = AI görseli − AI'nın kendi yumuşak zemini) aktarılır. Eski `--zemin-modu elips` yönteminde AI zemini ürün çevresinde elips olarak kalıyor, marka zemini ile ışık/ton farkı pencere gibi görünüyordu.

## Zen Kasım 2026 kilidi (9 Ara 2026, Sahip onayı)
- Zen'in Kasım 2026 görünümü kilitli: `brands/zen-pirlanta/kasim2026/kilit/` (kilit.json, altın master + is.json, 8 altın statik).
- `kasim2026.py uret --marka zen` görünümü belirleyen dosyalardan biri değişmişse üretmez.
- Motor değişikliği yapıldıysa: `python3 kasim2026_kilit.py dogrula --marka zen --imzala`. Çıktılar aynıysa imzalar; farklıysa durur, `--fark-dizin` ile önce/sonra çıkarılır, Sahip onayı olmadan yeniden kilitlenmez.
- BD ve DD kilitsiz.
