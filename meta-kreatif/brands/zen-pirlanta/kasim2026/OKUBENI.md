# Zen · Ajans Kasım 2026 hero paketi (A / B)

Kaynak: ajansın ZEN_HERO_ŞABLON.psd (A) ve ZEN_HERO_ŞABLON__5_.psd (B), 4685x1920, 4 artboard. Kit eki `kasim2026_zen`; ana kitten sonra açılır (`tar -xzf -C /home/claude`).

## Yapı
- `A/<artboard>/`, `B/<artboard>/` (1080x1080_meta, 1080x1350_meta, 1080x1920_meta_story, 1080x1920_meta_reels)
  - `bilesik_urunsuz.png`: ÜRÜN grubu kapalı bileşik (RGBA, artboard boyu).
  - `_bilesik_urunlu_referans.png`: PSD'deki örnek ürünle bileşik (yalnız karşılaştırma).
  - `katmanlar/NN_<grup>__<katman>.png`: ÜRÜN dışındaki her katman, artboard boyunda şeffaf tuvalde kendi konumunda (taşan kısım kırpılı). NN = PSD alttan üste sıra.
- `katmanlar_A.json`, `katmanlar_B.json`: katman listesi, bbox (artboard koordinatı), opaklık, karışım, efektler; ÜRÜN yer tutucusunun bbox'ı.
- `yazi_olcum_A.json`, `yazi_olcum_B.json`: yazı katmanları; metin, FontSet, transform, punto_px (= punto_ham × transform ölçeği), renk, tracking, leading, hizalama, alt çizgi, efektler.
- `font/` ZonaPro-SemiBold.ttf, ZonaPro-SemiBoldItalic.ttf (Türkçe karakterler tam; ₺ yok).
- `logo/` logo_siyah.svg/.png, logo_beyaz.ai/.svg/.png (PNG 2400 px genişlik, şeffaf).
- `zen_arka_plan.jpg` (1080x1920), `referans/sablon_A.jpg`, `referans/sablon_B.jpg`, `referans/PROMPT.docx` + `PROMPT.md` (metin).

## Notlar
- Zemin ayrı katman değil: bej sahne iki PSD'de de ÜRÜN grubundaki fotoğrafın içinde. Ürünsüz bileşikte ürün alanı şeffaf; zemin olarak `zen_arka_plan.jpg` kullanılır.
- A: TEMA grubu = `Layer 69` (koyu faset panel, akıllı nesne) + `Color Fill 1` (kırmızı bant #C10230). Logo beyaz.
- B: `YAZI ALTI RENK` = bej geçiş pikseli (Katman 90/91/92). Logo siyah. Rozet metni üstte, siyah.
- Fiyat altı kırmızı çizgi ayrı şekil değil: fiyatın kırmızı (#C10230) altı çizili kopyası altta, beyaz/koyu fiyat üstte (A: "67.490 TL kopya" ×2, B: "67.490 TL kopya(2)" + "67.490 TL").
- Fontlar: A'da "1,25 Karat" satırı **ZonaPro-Regular** (pakette yok; kitteki Zen Regular-TR yamalı kullanılabilir, Ğ ğ eksik). Diğer tüm satırlar SemiBold / SemiBoldItalic. FontSet'te ayrıca AdobeInvisFont ve MyriadPro-Regular geçiyor, hiçbir metin çalışmasında kullanılmıyor (Photoshop varsayılanları).
- Leading oto (×1,2); `leading_px` boş olan satırlarda satır aralığı = punto_px × 1,2.
- 9:16 güvenli alan [65,270,1015,1248]: story'de fiyat ve logo alt sınırı aşıyor, reels'te logo ~7 px aşıyor. Şablona alınırken düzeltilecek.
