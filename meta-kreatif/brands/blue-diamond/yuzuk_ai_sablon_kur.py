"""Ekim 26 · Yüzük (AI sahne) şablonu: Ekim 26'nın metin katmanı birebir (ürün adı, Son 90 Günün En Düşük Fiyatı
kutusu, eski/güncel fiyat, 3 taksit rozeti, logo, konumlar); zemin + ışık + ürün Higgsfield ile tek 9:16 sahnede
üretilir (yatık yüzük, yukarıdan açı — Sahip'in 16 Eki 2026'da seçtiği 't1' varyantı).

Akış: ai_istem.py (Higgsfield istemi) -> Higgsfield gpt_image_2_5 4k 9:16 -> ai_sahne_hazirla.py (3 format plakası)
      -> is_isle.py --sahne (metin katmanı + video).
Ekim 26 değişirse bu script yeniden çalıştırılır (metin katmanı oradan kopyalanır).
  python yuzuk_ai_sablon_kur.py"""
import json
from pathlib import Path

HERE = Path(__file__).parent
KAYNAK = HERE / "sablon_ekim26.json"
HEDEF = HERE / "sablon_ekim26_yuzuk.json"

ISTEM = """Vertical luxury jewelry advertising photograph, photorealistic macro studio shot, no text anywhere.

PRODUCT - reproduce EXACTLY the ring in the product reference images, same design, do not invent details: {urun_tarifi} No extra stones, no halo unless the product has one.

STYLE REFERENCE - the last reference image shows ONLY the camera angle, lighting, surface and background to match. The ring design must come from the product reference images, never from the style image.

CAMERA ANGLE - the ring lies on the surface and is seen from a high angle, about 40 degrees above: the center stone faces the camera at the top of the ring, the band forms an open ellipse below it, both shoulders clearly visible, a little of the inner band visible.

COMPOSITION - the ring small in the frame, horizontally centered, occupying only the middle third of the frame height, lots of empty dark space above and below.

LIGHT AND BACKGROUND - deep navy blue studio, smooth gradient, a few large soft out-of-focus blue bokeh circles in the far background. Dark navy satin-gloss surface with a soft natural contact shadow and no hard reflection. Neutral white key light on the ring so the white gold reads true neutral silver-white and the diamonds colorless white (no blue tint on the product); the blue stays in the background, with only a very subtle cool rim on the band edges. Crisp white specular highlights on the polished metal, the diamonds sparkle with white and subtle rainbow fire. Whole ring in sharp focus, high-end jewelry catalog quality, rich contrast.

No text, no logo, no watermark, no props, no hands, no box."""

ORNEK_TARIF = ("polished white gold solitaire ring. One small round brilliant-cut center diamond (0.15 carat) held by "
               "four wide, flat, pointed petal-shaped white-gold prongs. Under the head a tall V-shaped split support. "
               "On top of each shoulder a single row of 7 small round pave diamonds, starting next to the head. Flat "
               "polished band with crisp straight edges. Inside the band an engraving: the word 'blue', three tiny "
               "rose-gold hearts and one tiny blue diamond.")


def main():
    import sys
    if HEDEF.exists() and json.loads(HEDEF.read_text(encoding="utf-8")).get("kilit") and "--kilidi-ac" not in sys.argv:
        raise SystemExit("sablon_ekim26_yuzuk.json kilitli (Sahip onayı, 17 Eki 2026). Değişiklik yalnız Sahip onayıyla: "
                         "--kilidi-ac ile yeniden kur, sonra kilit.py kur ile yeniden kilitle.")
    T = json.loads(KAYNAK.read_text(encoding="utf-8"))
    U = T["uretim"]
    T["name"] = "Blue Diamond — Ekim 26 · Yüzük (AI sahne)"
    T["surum"] = {"ad": "Ekim 26 · Yüzük", "kaynak": "sablon_ekim26.json", "tarih": "2026-10-16",
                  "icerik": "Ekim 26 metin katmanı birebir; zemin, ışık ve ürün Higgsfield sahnesi (yatık yüzük, "
                            "yukarıdan açı). Yalnız yüzükler için."}
    T["note"] = ("Ekim 26 ile aynı yerleşim ve metinler. Fark: zemin + ışık + ürün tek AI sahnesinden gelir "
                 "(lacivert stüdyo, bokeh, saten-parlak yüzey, yumuşak gölge). Ürün packshot referansıyla yeniden "
                 "çizilir: taş sayısı, tırnak şekli ve gravür her üretimde ürün fotoğrafıyla karşılaştırılır.")
    T["uretim"] = {
        "motor": "higgsfield",
        "sahne": "ai",
        "kaydir": U["kaydir"],
        "urun_alani": U["urun_alani"],
        "kacin": U["kacin"],
        "nefes_payi_px": U.get("nefes_payi_px", 48),
        # Sahip, 17 Eki 2026: ürüne göre yalnız ürünün boyu ve konumu değişir, diğer öğeler yerinde kalır (yerlesim.py)
        "guvenli_alan": {"1x1": [40, 40, 1040, 1040], "4x5": [40, 40, 1040, 1310], "9x16": [65, 270, 1015, 1248]},
        "yerlesim_kurali": ("Ürün maskesi her sabit öğeden (başlık, rozet, kırmızı kutu, fiyat, logo) en az nefes_payi_px "
                            "uzakta ve guvenli_alan içinde. Hedef urun_alani kuralı; sığmazsa ortada küçült (en çok %20), "
                            "sonra dikey kaydır (±60 px), sonra küçült. Yatay kaydırma yalnız işte istenirse. "
                            "İşe özel: is.json 'yerlesim': {'hepsi'|'4x5': {'olcek', 'dx', 'dy', 'yatay_serbest'}}."),
        "video": U.get("video", ["4x5", "9x16"]),
        # Sahip, 16 Eki 2026: "videoda görsel titriyor, sadece ürünün doğru yerlerinde ışıltı olsun" —
        # sabit kamera; yalnız taş noktalarında yumuşak ışıltı (ana taş + omuz taşları, sırayla)
        "video_hareket": "sabit",
        "ai": {
            "model": "gpt_image_2_5",
            "params": {"quality": "high", "resolution": "4k", "aspect_ratio": "9:16", "background": "opaque", "count": 1},
            "kredi_gorsel_basi": 4.25,
            "istem": ISTEM,
            "ornek_tarif": ORNEK_TARIF,
            "referanslar": "ürünün tüm packshot'ları (önden, yandan) image_references olarak; en sona stil referansı",
            "stil_referansi": {"job_id": "663008ae-f1a2-47a6-ae33-a673fd0e6a42",
                               "aciklama": "0,15 ct Tektaş t1 varyantı — açı, ışık ve zemin örneği"},
            # renk_kalan: üründeki mavi ışık renginin kalan oranı (Sahip, 17 Eki 2026: ürün mavi görünmesin)
            "hazirla": {"pay": 0.88, "yansima": 0.30, "bulanik": 0.05, "renk_kalan": 0.2, "statik_isilti": 1},
        },
        "not": ("Sahne tek 9:16 master'dan 3 formata kırpılır (ai_sahne_hazirla.py); ürün kutusu şablonun urun_alani "
                "ve kacin değerleriyle oturur, master yetmezse zemin yerelde genişletilir. Plakalar son kanvas "
                "koordinatındadır (9:16 kaydırması dahil)."),
    }
    # Sahip, 17 Eki 2026: kırmızı kutu yazısı ürün sayfasındaki rozete göre — "Son 90 Günün" yalnız sitede o rozet
    # varsa; "Son 10 Günün" rozetli ürünlerde son10 kutusu. Kutu boyu, rengi, konumu aynı; yalnız rakam değişir.
    T["asset_secimi"] = {"alan": "kirmizi_kutu", "varsayilan": "son90",
                         "secenekler": {"son90": {},
                                        "son10": {f"kutu_{f}": f"firsat/kutu10_{f}.png" for f in ("1x1", "4x5", "9x16")}}}
    T["fields"] = dict(T["fields"])
    T["fields"]["_sabit"] = ("Kırmızı kutu (yalnız rakamı rozete göre), 3 taksit rozeti, logo ve tüm konumlar değişmez; "
                             "zemin, ışık ve ürün AI sahnesinden gelir.")
    T["fields"]["kirmizi_kutu"] = ("Ürün sayfasındaki fiyat rozetine göre: 'son90' (SON 90 GÜNÜN EN DÜŞÜK FİYATI, varsayılan) "
                                   "| 'son10' (SON 10 GÜNÜN EN DÜŞÜK FİYATI). Rozet yoksa iş üretilmez, Sahip'e sorulur.")
    T["fields"]["urun_tarifi"] = ("İsteğe bağlı: Higgsfield için İngilizce ürün tarifi (taş, tırnak, omuz taşları, "
                                  "band, gravür). Verilmezse packshot'a bakılarak yazılır.")
    HEDEF.write_text(json.dumps(T, ensure_ascii=False, indent=1), encoding="utf-8")
    print(HEDEF)


if __name__ == "__main__":
    main()
