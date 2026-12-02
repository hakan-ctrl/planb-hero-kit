"""Zen Pırlanta — Ekim 26 · Yüzük (AI sahne) şablonu.
Metin katmanı sablon_ekim26.json'dan birebir (ct + ürün adı + slogan, 'XX TL yerine' + kalın fiyat, rozet, logo);
zemin + ışık + ürün Higgsfield ile tek 9:16 sahnede üretilir: bordo saten fonun önünde, havada dik duran yüzük; kaide yok
(Sahip, 17 Eki 2026: "alttaki kahverengi standı kaldır, onu istemiyoruz"). Stil referansı: pilot sahnesinin kaidesi
silinmiş hali (kaynak/kaidesiz.py).
Akış: ai_istem.py -> Higgsfield gpt_image_2_5 4k 9:16 -> ai_sahne_hazirla.py -> is_isle.py --sahne.
  python yuzuk_ai_sablon_kur.py"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
KAYNAK = HERE / "sablon_ekim26.json"
HEDEF = HERE / "sablon_ekim26_yuzuk.json"

ISTEM = """Vertical luxury jewelry advertising photograph, photorealistic studio shot, no text anywhere.

PRODUCT - reproduce EXACTLY the ring in the product reference images, same design, do not invent details: {urun_tarifi} No extra stones, no halo unless the product has one.

STYLE REFERENCE - the last reference image shows ONLY the camera angle, lighting, satin and background to match. The ring design must come from the product reference images, never from the style image.

CAMERA ANGLE - the ring floats upright in the air, seen from the front and slightly above (about 15 degrees): the center stone at the top facing the camera, the band forming an open ellipse below it, the inner band visible.

COMPOSITION - the ring small in the frame, horizontally centered, its top at about 37 percent and its base at about 54 percent of the frame height; below the ring only dark burgundy satin folds, nothing under or behind the ring; the top 35 percent of the frame is empty, very dark background for text.

LIGHT AND BACKGROUND - rich deep burgundy satin drapery, soft large folds clearly visible, softly lit, elegant and moody; the top of the frame dark burgundy (not pure black), dark enough for white text. No podium, no pedestal, no stand, no display base. Neutral white key light on the ring so the white gold reads true neutral silver-white and the diamonds colorless white (no red tint on the product); the red stays in the satin. Crisp white specular highlights on the polished metal, the diamonds sparkle with white and subtle rainbow fire. Whole ring in sharp focus, background satin softly out of focus, high-end jewelry catalog quality.

No text, no logo, no watermark, no props, no podium, no stand, no hands, no box."""

ORNEK_TARIF = ("polished white gold solitaire ring. One round brilliant-cut center diamond (0.70 carat) held by four "
               "wide, flat, petal-shaped white-gold prongs that curve outward like small leaves. Smooth, flat, polished "
               "band of even width. On the outside of one shoulder, next to the head, a small inlaid rose-gold 'ZEN' "
               "emblem. Inside the band an engraving: one tiny round diamond, an infinity sign and the word 'ZEN'.")

# Ürün alanı: ajans finallerindeki yüzük kutusu (ISNet, metinsiz plaka): 1:1 x305–772 y477–802; 4:5 y591–914;
# 9:16 y714–1035 (+20 px metin bloğu kaydırması). pay 0.88 ile bu yüzük aynı boyda oturur.
URUN_ALANI = {"1x1": {"cx": 538.5, "taban": 802, "max_w": 520, "max_h": 369, "ust": 433},
              "4x5": {"cx": 538.5, "taban": 914, "max_w": 520, "max_h": 369, "ust": 545},
              "9x16": {"cx": 538.5, "taban": 1055, "max_w": 520, "max_h": 369, "ust": 686}}
# rozet: merkez + (yarıçap 91 + nefes payı 48)
KACIN = {"1x1": [[943.5, 519.5, 139]], "4x5": [[943.5, 564.5, 139]], "9x16": [[913.5, 707.5, 139]]}


def main():
    if HEDEF.exists() and json.loads(HEDEF.read_text(encoding="utf-8")).get("kilit") and "--kilidi-ac" not in sys.argv:
        raise SystemExit("sablon_ekim26_yuzuk.json kilitli. Değişiklik yalnız Sahip onayıyla: --kilidi-ac ile yeniden kur, "
                         "sonra kilit.py kur ile yeniden kilitle.")
    T = json.loads(KAYNAK.read_text(encoding="utf-8"))
    T["name"] = "Zen Pırlanta — Ekim 26 · Yüzük (AI sahne)"
    T["surum"] = {"ad": "Ekim 26 · Yüzük", "kaynak": "sablon_ekim26.json", "tarih": "2026-10-17",
                  "icerik": "Ekim 26 metin katmanı birebir; zemin, ışık ve ürün Higgsfield sahnesi (bordo saten önünde havada "
                            "dik yüzük, kaide yok). Yalnız yüzükler için."}
    T["note"] = ("Ekim 26 ile aynı yerleşim ve metinler. Fark: zemin + ışık + ürün tek AI sahnesinden gelir "
                 "(bordo saten, kaidesiz, nötr beyaz ışık). Ürün packshot referansıyla yeniden çizilir: taş sayısı, "
                 "tırnak şekli, ZEN amblemi ve gravür her üretimde ürün fotoğrafıyla karşılaştırılır.")
    for f in T["formats"].values():  # AI şablonunda zemin sahneden gelir; ajans plakası yalnız önizleme yedeği
        f.pop("background_image", None)
    T["uretim"] = {
        "motor": "higgsfield",
        "sahne": "ai",
        "kaydir": {},
        "urun_alani": URUN_ALANI,
        "kacin": KACIN,
        "nefes_payi_px": 48,
        "guvenli_alan": {"1x1": [40, 40, 1040, 1040], "4x5": [40, 40, 1040, 1310], "9x16": [65, 270, 1015, 1248]},
        "yerlesim_kurali": ("Ürün maskesi her sabit öğeden (metin, rozet, fiyat, logo) en az nefes_payi_px uzakta ve "
                            "guvenli_alan içinde. Hedef urun_alani kuralı; sığmazsa ortada küçült (en çok %20), sonra dikey "
                            "kaydır (±60 px), sonra küçült. İşe özel: is.json 'yerlesim'."),
        "video": ["1x1", "4x5", "9x16"]  # Sahip, 17 Eki 2026: "tüm boyutları statik ve video olarak",
        "video_hareket": "sabit",
        "ai": {
            "model": "gpt_image_2_5",
            "params": {"quality": "high", "resolution": "4k", "aspect_ratio": "9:16", "background": "opaque", "count": 1},
            "kredi_gorsel_basi": 4.25,
            "istem": ISTEM,
            "ornek_tarif": ORNEK_TARIF,
            "referanslar": "ürünün tüm packshot'ları (önden, yandan) image_references olarak; en sona stil referansı",
            # Sahip, 17 Eki 2026: "zen arkaplan rengini %15 kadar aç çok koyu olmuş" -> kaynak/zemin_ac.py (kazanç 2,4)
            "stil_referansi": {"dosya": "urunler/3001692055/ai_sahne_v1_acik/master.png",
                               "media_id": "df25fdc0-6d52-4a7f-9376-92cf14b39620",
                               "aciklama": "0,70 Hera pilotu (v1), kaidesi silinmiş, zemini açılmış — açı, ışık, saten"},
            # havada duran yüzük: yansıma yok, yansıma kısma kapalı
            # kaide_lab_b: model yine de kaide çizerse sıcak renkli (b* > 8) kaide üründen sayılmaz
            "hazirla": {"pay": 0.88, "yansima": 1.0, "bulanik": 0.0, "renk_kalan": 1.0, "statik_isilti": 1,
                        "kaide_lab_b": 8},
        },
        "not": "Sahne tek 9:16 master'dan 3 formata kırpılır (ai_sahne_hazirla.py); plakalar son kanvas koordinatındadır.",
    }
    T["fields"] = dict(T["fields"])
    T["fields"]["_sabit"] = "Rozet görünümü, logo, fontlar ve tüm konumlar değişmez; zemin, ışık ve ürün AI sahnesinden gelir."
    T["fields"]["urun_tarifi"] = ("İsteğe bağlı: Higgsfield için İngilizce ürün tarifi (taş, tırnak, omuz, ZEN amblemi, "
                                  "gravür). Verilmezse packshot'a bakılarak yazılır.")
    HEDEF.write_text(json.dumps(T, ensure_ascii=False, indent=1), encoding="utf-8")
    print(HEDEF)


if __name__ == "__main__":
    main()
