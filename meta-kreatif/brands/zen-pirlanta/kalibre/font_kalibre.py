"""Zen Ekim 26 finalindeki her metin satırı için font ağırlığı, boyut, harf aralığı ve baseline'ı bulur.
Final kırpımı (min kanal = beyazlık) ile aday render'ın mürekkep IoU'su en yüksek olan seçilir.
  python font_kalibre.py <final.jpg> <cikti.json>"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
FONTS = {k: str(HERE.parent / "fonts" / v) for k, v in {
    "Light": "ZonaPro-Light.otf", "Regular": "ZonaPro-Regular.ttf", "SemiBold": "ZonaPro-SemiBold.otf",
    "Bold": "ZonaPro-Bold.otf"}.items()}


def whiteness(im):
    a = np.asarray(im.convert("RGB")).astype(np.float32)
    return a.min(2)


def render_line(text, font, tr, W, H, x, base):
    L = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(L)
    pen = x
    for ch in text:
        d.text((pen, base), ch, font=font, fill=255, anchor="ls")
        pen += font.getlength(ch) + tr
    return np.asarray(L).astype(np.float32)


def ink_box(a, thr):
    ys, xs = np.nonzero(a > thr)
    return xs.min(), ys.min(), xs.max(), ys.max()


def kalibre(wh, text, box, weights, sizes, trs, cx_fix=None):
    """box: finaldeki satır bölgesi (x0,y0,x1,y1) — yalnız bu satırın mürekkebi."""
    x0, y0, x1, y1 = box
    pad = 30
    crop = wh[y0 - pad:y1 + pad, x0 - pad:x1 + pad]
    bgv = np.percentile(crop, 20)
    tgt = np.clip((crop - bgv) / max(1, 235 - bgv), 0, 1)
    Hc, Wc = tgt.shape
    tb = ink_box(tgt * 255, 110)
    best = None
    for wname in weights:
        for sz in sizes:
            f = ImageFont.truetype(FONTS[wname], sz, layout_engine=ImageFont.Layout.RAQM)
            for tr in trs:
                r = render_line(text, f, tr, Wc + 200, Hc + 200, 100, 100 + Hc // 2) / 255
                rb = ink_box(r * 255, 110)
                # mürekkep kutularını hizala (sol-üst), sonra IoU
                dx, dy = tb[0] - rb[0] + 100, tb[1] - rb[1] + 100
                rr = r[100 - dy + 0:100 - dy + Hc, 100 - dx:100 - dx + Wc] if False else None
                sx, sy = rb[0] - tb[0], rb[1] - tb[1]
                if sx < 0 or sy < 0:
                    continue
                rr = r[sy:sy + Hc, sx:sx + Wc]
                if rr.shape != tgt.shape:
                    continue
                inter = np.minimum(rr, tgt).sum()
                uni = np.maximum(rr, tgt).sum()
                iou = inter / uni
                wdiff = abs((rb[2] - rb[0]) - (tb[2] - tb[0]))
                if best is None or iou > best[0]:
                    base_final = (100 + Hc // 2) - sy - pad + y0  # baseline final koordinatında
                    pen0_final = 100 - sx - pad + x0
                    best = (iou, wname, sz, tr, wdiff, base_final, pen0_final)
    iou, wname, sz, tr, wdiff, base, pen0 = best
    return {"metin": text, "agirlik": wname, "boyut": sz, "harf_araligi_px": tr,
            "tracking_binde": round(tr * 1000 / sz, 1), "baseline": int(base), "pen_x": int(pen0),
            "iou": round(float(iou), 3), "genislik_farki": int(wdiff),
            "final_ink": [int(v) for v in box]}


def main():
    im = Image.open(sys.argv[1])
    wh = whiteness(im)
    spec = json.loads(Path(sys.argv[3]).read_text(encoding="utf-8")) if len(sys.argv) > 3 else None
    out = []
    for s in spec:
        r = kalibre(wh, s["metin"], s["box"], s.get("agirlik", list(FONTS)), range(*s["boyut"]),
                    [t / 2 for t in range(*s.get("tr", (-8, 9)))])
        print(json.dumps(r, ensure_ascii=False))
        out.append(r)
    Path(sys.argv[2]).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
