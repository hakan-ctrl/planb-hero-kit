# DD ajans hero paketi · Kasım 2026 (A / B)
Kaynak: ajansın D_HERO_ŞABLON.psd (A, altın saten) ve D_HERO_ŞABLON__3_.psd (B, beyaz üst alan + sarı kristal panel). Orijinal PSD'ler pakette yok (33 MB / 309 MB), Sahip'te.

## Yapı
- `A_altin_saten/`, `B_beyaz_kristal/`: artboard klasörleri `1080x1080_meta`, `1080x1350_meta`, `1080x1920_meta_story`, `1080x1920_meta_reels`.
  - `bilesik_urunsuz_<artboard>.png`: ÜRÜN grubu gizli bileşik.
  - `katmanlar/NN_<grup>_<katman>.png`: artboard boyunda, artboard'a kırpılmış, efektler uygulanmış tek katman. `_tam.png`: pixel/akıllı nesne katmanının kırpılmamış hali (konum `katmanlar.json` → bbox_abs/bbox_artboard).
  - `katmanlar.json`: sıra, grup, tür, bbox, opaklık, karışım, akıllı nesne bilgisi.
  - `yazi_olcum_<A|B>.json`: yazı katmanları (bbox, metin, satır sayısı, transform, FontSet, punto ham ve transformlu px, tracking, leading, renk, alt çizgi, büyük harf, hizalama, efektler) + yazı dışı katmanların efektleri (gradyan durakları vb.).
- `A_altin_saten/D_Diamond_arka_plan.jpg`: A teması saten zemin (1448x2576).
- `fontlar/` Aviano Sans Black, Bold. `logo/Logo.svg`. `referans/` font açıklamalı önizlemeler. `istemler/` iki AI master istemi (md + docx).
- `psd_cikar.py`, `yazi_olc.py`: bu paketi üreten scriptler (psd-tools 1.27 + aggdraw + scikit-image).

## Notlar
- Ürün katmanları hariç tutuldu: A'da `Katman 91` (pixel), B'de `Katman 93-96` (akıllı nesne). A'da üst bölümdeki saten zemin ürün katmanının içindeydi; bileşiklerde üst alan boş (beyaz). Üst zemin için `D_Diamond_arka_plan.jpg`.
- Katmanlar: TEMA (A: `Katman 92` altın gradyan zemin, `Color Fill 1 kopya` şerit bandı; B: `Layer 581 kopya 2` kristal panel akıllı nesnesi + altın gradyanlı şerit bandı, 1080x1080 ve story'de altta `Katman 92` de görünür durumda), LOGO (vektör akıllı nesne + renk kaplama), YAZI (şerit, ad, fiyat).
- Şerit bandı solid fill + Gradient Overlay: A krem, B altın (#B8AA49 ↔ #DCCE6C). Renkler JSON'da.
- Yazılar iki temada birebir aynı ölçüde. Renk #333333. Şerit: Aviano Sans Black, ~43,6 px, tracking 20, tümü büyük harf. Ad: Bold, tümü büyük harf; 1080x1080 ve reels tek satır ~44,3 px, 1080x1350 ve story iki satır ~51,2 px (leading 54,5). Fiyat: Bold, alt çizgi fontun kendi Underline özelliği (ayrı katman yok); 1080x1080/reels ~72,4 px, 1350/story ~83,6 px. Hepsi ortalı.
- Şerit katman metni "Son 90 Günün En Düşük Fİyatı" (büyük İ); tümü büyük harfte FİYATI görünür, doğru.
- FontSet'te Aviano Sans Black/Bold dışında AdobeInvisFont ve MyriadPro-Regular var; Photoshop'un varsayılan kayıtları, hiçbir metin parçasında kullanılmıyor.
- Story artboard'unda fiyat (1274–1341) ve logo (1468–1531) Meta 9:16 güvenli alanının (alt 1248) dışında; reels yerleşimi güvenli alanın içinde.
