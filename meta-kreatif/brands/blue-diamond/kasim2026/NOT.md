# BD ajans hero paketi · Kasım 2026 (A/B)

Kaynak: ajansın `BLUE_HERO_ŞABLON.psd` (A) ve `BLUE_HERO_ŞABLON__4_.psd` (B), 4685×1920, 4 artboard. PSD'ler pakette yok (A 147 MB, B 38 MB); katmanlar buradan çıkarıldı.

## Varyantlar
- **A** — bej bant + lacivert poligon panel. Fiyat iddiası bantta (#00052F), ad/fiyat beyaz, beyaz logo.
- **B** — panel yok. Fiyat iddiası üstte beyaz, ad/fiyat #002856, renkli logo (#002856).

## Klasörler
- `A|B/<fmt>/` — fmt: `1x1` (1080x1080_meta), `4x5` (1080x1350_meta), `9x16_story` (1080x1920_meta_story), `9x16_reels` (1080x1920_meta_reels).
  - `katmanlar/NN_<grup>_<katman>.png`: ürün yer tutucusu hariç her katman, artboard boyutunda RGBA, artboard koordinatında yerinde.
  - `bilesik_urunsuz.png`: ürünsüz bileşik (metinli). `bilesik_urunsuz_metinsiz.png`: yalnız zemin/bant/panel/logo.
  - `psd_onizleme_urunlu.jpg`: Photoshop'un kaydettiği bileşikten artboard kırpımı (karşılaştırma için).
- `A|B/yazi_olcum_<A|B>.json`: yazı katmanları (artboard, katman, bbox, metin, FontSet, transform, punto ham ve px, renk, tracking, leading, hizalama, efektler).
- `katman_listesi.json`: artboard başına tüm katmanlar, bbox, dosya, notlar.
- `fontlar/`, `logolar/` (Beyaz_logo.svg, Renkli_logo.svg; viewBox 459.42×98.01), `zemin/BLUE_ARKA_PLAN.jpg` (mavi-krem, 1448×2576), `referans/` (sablon_A = Şablon.jpg, sablon_B = Şablon__6_.jpg), `prompt/PROMPT.docx` + `PROMPT.md`.
- `cikar.py`: çıkarım scripti (psd-tools 1.27).

## Dikkat
- **Ürün katmanı zeminli tam sahne fotoğrafıdır** (ÜRÜN grubunda `Katman 89/90`, opak). Ajansın mavi-krem zemini bu fotoğrafın içinde; ayrı zemin katmanı yok. Bu yüzden ürünsüz bileşikte ürün/zemin alanı saydam. Boş zemin için `zemin/BLUE_ARKA_PLAN.jpg`. B'de TEMA grubu boş; B'nin tüm zemini ürün fotoğrafında.
- A bant (`Color Fill 1`): düz dolgu #9E9789 + Gradient Overlay. psd-tools overlay'i çizmediği için script ile yeniden çizildi: doğrusal, açı 0, ölçek %90, katmana hizalı; #A99C86 → #E8DFD6 (orta) → #A99C86. Şekil maskesi PSD'den.
- Logo akıllı nesnesinde Color Overlay (#002856) var ama PSD'de kapalı; ham raster kullanıldı (A beyaz, B lacivert).
- Ürünsüz bileşik, Photoshop bileşiğiyle opak bölgede ortalama 2,5–5,4/255 fark (yazı kenarı yumuşatma + JPEG).
- Leading 0,01 + AutoLeading açık: satır aralığı otomatik (Photoshop varsayılanı punto × 1,2).
- 9:16 story düzeninde logo alt kenarı y 1483: BD 9:16 güvenli alan alt sınırı 1248'in dışında. Reels düzeni logo altı 1253.
- Örnek metin "Pırlanta Safir Şans Kolyesi" yüzük görseli üzerinde; yer tutucu metin.

## Fontlar
- `ivy-presto-display-semi-bold.otf` → içi **IvyPresto Display SemiBold Italic** (italicAngle −12). Fiyat ve fiyat iddiası satırı için doğru font.
- `ivy-presto-text-semi-bold.otf` → **IvyPresto Text SemiBold** (dik, *Text* ailesi).
- **Eksik: dik IvyPresto Display SemiBold** (PSD'de ürün adı satırı `IvyPrestoDisplay-SemiBold`). Markadan istenecek; gelene kadar Text SemiBold yalnız yer tutucu olabilir (aynı görünüm değildir).
- Her iki dosyada Türkçe karakterler (Ş ş Ğ ğ İ ı Ü ü Ö ö Ç ç) var.

## PROMPT.docx notları
Arka plan "warm ivory-beige" diyor (gelen zemin mavi-krem), çıktı 5000×5000 ve ürün en çok 1000×1000; belirgin yansıma + zeminde ışıltı istiyor. Kullanılmadan önce Sahip teyidi gerekir.
