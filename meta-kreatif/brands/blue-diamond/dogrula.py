"""BD Hero şablonu doğrulama + önizleme.
1) Onion-skin: şablon katmanı (camgöbeği) referans reklamın üstüne bindirilir -> hizalama kontrolü
2) Temiz zemin: referanstaki yazı/logo alanları inpaint ile silinir (önizleme zemini; üretimde zemin Higgsfield'dan gelir)
3) 3 fiyat varyantı × 3 format render + pano
"""
import copy
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

HERE = Path(__file__).parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from build_sheets import sheet  # noqa: E402
from render import render  # noqa: E402

OUT = HERE / "out"
OUT.mkdir(exist_ok=True)
T = json.loads((HERE / "sablon_hero.json").read_text(encoding="utf-8"))
REF = {"1x1": "ref_1x1.jpg", "4x5": "ref_4x5.jpg", "9x16": "ref_9x16_b.jpg"}
REF_DATA = {"headline_1": "Su Yolu Bilekliklerde", "headline_2": "Işıltı Zamanı",
            "options": [{"label": "0,50 ct.", "price": 39990}, {"label": "1,00 ct.", "price": 69990}]}
OLC = json.loads((HERE / "referans" / "olcumler.json").read_text())


def ref_img(fmt):
    from hizala import ref_canvas  # ölçeksiz kırp/pad: ölçüm koordinatları aynen geçerli
    return ref_canvas(fmt)


def exact_template(T0=None):
    """Onion-skin için 9:16'nın referanstaki birebir konumu (safe zone kaydırması geri alınmış)."""
    E = copy.deepcopy(T0 if T0 is not None else T)
    E["strict_safe_zone"] = False
    E["price_format"] = {**E["price_format"], "pattern": "{amount} TL"}
    for s in E["formats"]["9x16"]["slots"]:
        if s["type"] == "price_block":
            s["label"]["baseline"] += 60; s["price"]["baseline"] += 60; s["box"][1] += 60
        if s.get("field") == "logo":
            s["box"][1] += 60
        if s.get("field") == "headline_1":
            s["baseline"] -= 2; s["box"][1] -= 2
    return E


def onion(fmt, E):
    ref = ref_img(fmt)
    layer, rep = render(E, fmt, REF_DATA, {}, HERE, overlay=True)
    a = np.asarray(layer.getchannel("A"))
    base = np.asarray(ref).astype(float) * 0.55
    cyan = np.zeros_like(base); cyan[..., 1] = 255; cyan[..., 2] = 255
    k = (a[..., None] / 255.0) * 0.85
    out = Image.fromarray((base * (1 - k) + cyan * k).astype(np.uint8))
    return out, rep


def clean_plate(fmt):
    """Referanstaki beyaz yazı + logo + ayraç bölgelerini maskeleyip inpaint ile siler (yalnızca önizleme)."""
    ref = np.asarray(ref_img(fmt))
    o = OLC[{"1x1": "ref_1x1", "4x5": "ref_4x5", "9x16": "ref_9x16_b"}[fmt]]
    sy = 1.0
    white = ((ref > 175).all(2)).astype(np.uint8)
    mask = np.zeros(white.shape, np.uint8)
    for k in ("h1", "h2", "lab", "pri", "logo"):
        y0, y1 = int(o[k]["ink_top"] * sy) - 14, int(o[k]["ink_bottom"] * sy) + 14
        x0 = min(o[k]["x"][0], o[k].get("x_sag", o[k]["x"])[0]) - 14
        x1 = max(o[k]["x"][1], o[k].get("x_sag", o[k]["x"])[1]) + 14
        mask[y0:y1, x0:x1] = white[y0:y1, x0:x1]
    # ayraç çizgisi (daha soluk olabilir)
    lab, pri = o["lab"], o["pri"]
    mask[int(lab["ink_top"] * sy) - 4:int(pri["ink_bottom"] * sy) + 4, 535:548] |= \
        (ref[int(lab["ink_top"] * sy) - 4:int(pri["ink_bottom"] * sy) + 4, 535:548].mean(2) > 70).astype(np.uint8)
    mask = cv2.dilate(mask, np.ones((7, 7), np.uint8))
    return Image.fromarray(cv2.inpaint(ref, mask * 255, 9, cv2.INPAINT_TELEA))


if __name__ == "__main__":
    E = exact_template()
    onions = []
    for fmt in REF:
        img, rep = onion(fmt, E)
        img.save(OUT / f"onion_{fmt}.png")
        onions.append(img)
        print(fmt, "onion:", [r for r in rep if "uyari" in r] or "uyarı yok")
    sheet(onions, [f"Hizalama · {f} (camgöbeği = şablon)" for f in REF], 0.42, 3, OUT / "pano_hizalama.png")

    data = json.loads((HERE / "demo_data.json").read_text(encoding="utf-8"))
    VAR = {"guncel": "Güncel fiyat", "taksit": "3 taksit", "fiyatsiz": "Fiyatsız"}
    renders = {}
    for fmt in REF:
        plate = clean_plate(fmt)
        plate.save(OUT / f"zemin_{fmt}.png")
        for v in VAR:
            img, rep = render(T, fmt, data, {"background": plate}, HERE, variant=v)
            img.convert("RGB").save(OUT / f"bd_hero_{v}_{fmt}.png")
            renders[(fmt, v)] = img
            warn = [r for r in rep if "uyari" in r]
            print(fmt, v, [r.get("text") for r in rep if r.get("slot") == "price_block"], warn or "")
            ov, _ = render(T, fmt, data, {}, HERE, overlay=True, variant=v)
            ov.save(OUT / f"bd_hero_{v}_{fmt}_overlay.png")
        dbg, _ = render(T, fmt, data, {"background": plate}, HERE, debug=True, variant="taksit")
        dbg.convert("RGB").save(OUT / f"bd_hero_debug_{fmt}.png")
    sheet([renders[("4x5", v)] for v in VAR], [f"{t} · 4:5" for t in VAR.values()], 0.45, 3,
          OUT / "pano_varyant_4x5.png")
    sheet([renders[(f, "guncel")] for f in REF], [f"Güncel · {f}" for f in REF], 0.42, 3,
          OUT / "pano_formatlar.png")
