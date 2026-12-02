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
