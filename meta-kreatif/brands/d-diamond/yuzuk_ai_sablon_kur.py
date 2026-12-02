"""D Diamond — Ekim 26 · Yüzük (AI sahne) şablonu.
Metin katmanı sablon_ekim26.json'dan birebir (başlık 2 satır, Son XX hap kutusu, ürün adı, üstü çizili eski + kalın
güncel fiyat, logo); zemin + ışık + ürün Higgsfield ile tek 9:16 sahnede: Ekim 26 0,50 yüzüğünün açısı (yandan, dik
duran yüzük), 1,00 ct topaz pilotunun zemini (parlak şampanya-altın yüzey, ışık desenleri). Sahip, 17 Eki 2026:
"0,50 karat için yaptığın süper olmuş onu kilitle, arkaplanı diğer 1 karat pırlanta topaz yüzük arkaplanı yap sadece";
topaz pilotunun açısı kullanılmaz. Stil referansı = kilit sahnesi (kaynak/kilit_zemin.py).
  python yuzuk_ai_sablon_kur.py"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
KAYNAK = HERE / "sablon_ekim26.json"
HEDEF = HERE / "sablon_ekim26_yuzuk.json"

ISTEM = """Vertical luxury jewelry advertising photograph, photorealistic studio shot, no text anywhere.

PRODUCT - reproduce EXACTLY the ring in the product reference images, same design, do not invent details: {urun_tarifi} No extra stones unless the product has them.

STYLE REFERENCE - the last reference image shows ONLY the camera angle, lighting, surface and background to match. The ring design must come from the product reference images, never from the style image.

CAMERA ANGLE - exactly the angle of the ring in the style reference: the ring stands upright on its band on a glossy surface, rotated about 60 degrees away from the front so it is seen mostly from the side, slightly from above; the band forms a narrow, tall, tilted ellipse, the head with the center stone at the top right, the inside of the band visible at the lower left; a soft, blurred, faint reflection of the ring on the surface below it.

COMPOSITION - the ring in the middle of the frame, horizontally centered, its top at about 23 percent and its base at about 46 percent of the frame height; the top 22 percent and the bottom 40 percent of the frame are calm, smooth and light, for dark text.

LIGHT AND BACKGROUND - warm champagne-gold studio: a smooth glossy pale-gold surface and a soft golden backdrop, gentle dappled caustic light patterns and soft light streaks on the backdrop, bright, airy and low contrast. Neutral white key light on the ring so the white gold reads true neutral silver-white and the stones colorless white (no yellow tint on the product); the gold stays in the background. Crisp white specular highlights on the polished metal, the stones sparkle with white and subtle rainbow fire. Whole ring in sharp focus, high-end jewelry catalog quality.

No text, no logo, no watermark, no props, no hands, no box."""

ORNEK_TARIF = ("polished white gold halo ring. A large rectangular colorless white topaz center stone (about 1.00 carat) "
               "with cut corners, faceted in a criss-cross pattern of large diagonal facets (checkerboard look, NOT a "
               "step-cut emerald with parallel steps), held by four round claw prongs. A rectangular halo with cut corners "
               "of small round diamonds around it. Slim polished band; the front part of each shoulder set with a single "
               "row of very tiny diamonds in a milgrain beaded setting, much smaller than the halo stones. Inside the band "
               "the 'D DIAMOND' logo engraving.")

# Ürün alanı: ajans finallerindeki yüzük kutusu (ISNet, metinsiz plaka): 1:1 y245–621, 4:5 y340–792,
# 9:16 (reels) y421–858 (+30 px metin bloğu kaydırması). pay 0.88.
URUN_ALANI = {"1x1": {"cx": 540, "taban": 621, "max_w": 400, "max_h": 427, "ust": 194},
              "4x5": {"cx": 540, "taban": 792, "max_w": 460, "max_h": 514, "ust": 278},
              "9x16": {"cx": 540, "taban": 888, "max_w": 440, "max_h": 497, "ust": 391}}


def main():
    if HEDEF.exists() and json.loads(HEDEF.read_text(encoding="utf-8")).get("kilit") and "--kilidi-ac" not in sys.argv:
        raise SystemExit("sablon_ekim26_yuzuk.json kilitli. Değişiklik yalnız Sahip onayıyla.")
    T = json.loads(KAYNAK.read_text(encoding="utf-8"))
    T["name"] = "D Diamond — Ekim 26 · Yüzük (AI sahne)"
    T["surum"] = {"ad": "Ekim 26 · Yüzük", "kaynak": "sablon_ekim26.json", "tarih": "2026-10-17",
                  "icerik": "Ekim 26 metin katmanı birebir; zemin, ışık ve ürün Higgsfield sahnesi: Ekim 26 0,50 yüzüğünün açısı, "
                            "1,00 ct topaz pilotunun zemini. Kilit referansı 0,50 Tektaş. Yalnız yüzükler için."}
    T["note"] = ("Ekim 26 ile aynı yerleşim ve metinler. Fark: zemin + ışık + ürün tek AI sahnesinden gelir. Ürün packshot "
                 "referansıyla yeniden çizilir: taş sayısı, tırnak şekli, halo ve gravür her üretimde karşılaştırılır.")
    for f in T["formats"].values():
        f.pop("background_image", None)
    T["uretim"] = {
        "motor": "higgsfield",
        "sahne": "ai",
        "kaydir": {},
        "urun_alani": URUN_ALANI,
        "kacin": {"1x1": [], "4x5": [], "9x16": []},
        "nefes_payi_px": 48,
        "guvenli_alan": {"1x1": [40, 40, 1040, 1040], "4x5": [40, 40, 1040, 1310], "9x16": [65, 270, 1015, 1248]},
        "yerlesim_kurali": ("Ürün maskesi her sabit öğeden (başlık, hap, ürün adı, fiyat, logo) en az nefes_payi_px uzakta ve "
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
            "stil_referansi": {"dosya": "urunler/2800091319/ai_sahne/master.png",
                               "media_id": "4e76bce5-90e8-4685-a29a-bc8246df4e62",
                               "aciklama": "Kilit sahnesi: Ekim 26 0,50 yüzüğü (açı) + 1,00 ct topaz pilot zemini"},
            # açık zemin: yansıma hafif kısılır; ürün rengi ilk pilotta ölçülür (altın ışık beyaz altını sarartabilir)
            "hazirla": {"pay": 0.88, "yansima": 0.6, "bulanik": 0.04, "renk_kalan": 1.0, "statik_isilti": 1},
        },
        "not": "Sahne tek 9:16 master'dan 3 formata kırpılır (ai_sahne_hazirla.py); plakalar son kanvas koordinatındadır.",
    }
    T["fields"] = dict(T["fields"])
    T["fields"]["_sabit"] = "Hap kutusu görünümü, logo, fontlar ve tüm konumlar değişmez; zemin, ışık ve ürün AI sahnesinden gelir."
    T["fields"]["urun_tarifi"] = ("İsteğe bağlı: Higgsfield için İngilizce ürün tarifi (taş, tırnak, halo, omuz, gravür). "
                                  "Verilmezse packshot'a bakılarak yazılır.")
    HEDEF.write_text(json.dumps(T, ensure_ascii=False, indent=1), encoding="utf-8")
    print(HEDEF)


if __name__ == "__main__":
    main()
