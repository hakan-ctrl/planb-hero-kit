"""Fırsat şablonu varlıkları: referanstan sabit öğeleri (kırmızı kutu, 3 taksit rozeti) piksel-birebir keser,
değişken + sabit tüm öğeleri silinmiş temiz zemini (inpaint) üretir.
  python firsat_hazirla.py  ->  firsat/kutu_{fmt}.png, firsat/rozet_{fmt}.png, firsat/zemin_{fmt}.png"""
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

HERE = Path(__file__).parent
REF = HERE / "referans" / "firsat"
OUT = HERE / "firsat"
OUT.mkdir(exist_ok=True)
OLC = json.loads((REF / "olcum.json").read_text())


def badge_radius(a, cx, cy, r_in):
    """Lacivert rozet diski -> zemin geçişi: mavi kanal yarı değer kesişimi (alt piksel)."""
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    d = np.hypot(xx - cx, yy - cy)
    B = a[..., 2]
    rs = np.arange(r_in + 20, r_in * 1.9, 0.25)
    prof = np.array([np.median(B[(d >= r - 0.5) & (d < r + 0.5)]) for r in rs])
    hi, lo = np.median(prof[:20]), np.median(prof[-20:])
    mid = (hi + lo) / 2
    i = np.where(prof < mid)[0][0]
    return float(rs[i - 1] + (prof[i - 1] - mid) / (prof[i - 1] - prof[i]) * 0.25)


def main():
    meta = {}
    for fmt, o in OLC.items():
        im = Image.open(REF / f"firsat_{fmt}.jpg").convert("RGB")
        a = np.asarray(im).astype(float)
        # kırmızı kutu: dikdörtgen, opak
        x0, y0, x1, y1 = o["redbox"]
        im.crop((x0, y0, x1 + 1, y1 + 1)).convert("RGBA").save(OUT / f"kutu_{fmt}.png")
        # rozet: daire, kenar yumuşak alfa
        cx, cy, ri = o["badge_inner"]
        R = badge_radius(a, cx, cy, ri)
        bx0, by0 = int(np.floor(cx - R - 1)), int(np.floor(cy - R - 1))
        bx1, by1 = int(np.ceil(cx + R + 1)), int(np.ceil(cy + R + 1))
        crop = im.crop((bx0, by0, bx1, by1)).convert("RGBA")
        yy, xx = np.mgrid[by0:by1, bx0:bx1] + 0.5
        alpha = np.clip(R - np.hypot(xx - (cx + 0.5), yy - (cy + 0.5)) + 0.5, 0, 1)
        crop.putalpha(Image.fromarray((alpha * 255).round().astype(np.uint8)))
        crop.save(OUT / f"rozet_{fmt}.png")
        # temiz zemin: başlık + fiyat (beyaz + kırmızı çizgi), kutu, rozet, logo silinir
        u8 = np.asarray(im)
        white = ((a.min(2) > 120) & ((a.max(2) - a.min(2)) < 70)).astype(np.uint8)
        redm = ((a[..., 0] > 70) & (a[..., 1] < 60) & (a[..., 2] < 70)).astype(np.uint8)
        mask = np.zeros(white.shape, np.uint8)
        for k in ("head_light", "head_bold", "old", "cur", "logo"):
            X0, Y0, X1, Y1 = o[k]
            mask[Y0 - 10:Y1 + 11, X0 - 10:X1 + 11] |= white[Y0 - 10:Y1 + 11, X0 - 10:X1 + 11]
        X0, Y0, X1, Y1 = o["strike"]
        mask[Y0 - 4:Y1 + 5, X0 - 4:X1 + 5] |= redm[Y0 - 4:Y1 + 5, X0 - 4:X1 + 5] | 1
        mask[y0 - 3:y1 + 4, x0 - 3:x1 + 4] = 1
        yy, xx = np.mgrid[0:mask.shape[0], 0:mask.shape[1]]
        mask[np.hypot(xx - cx, yy - cy) <= R + 3] = 1
        mask = cv2.dilate(mask, np.ones((5, 5), np.uint8))
        plate = cv2.inpaint(u8, mask * 255, 7, cv2.INPAINT_TELEA)
        Image.fromarray(plate).save(OUT / f"zemin_{fmt}.png")
        meta[fmt] = {"kutu_box": [x0, y0, x1 - x0 + 1, y1 - y0 + 1],
                     "rozet_box": [bx0, by0, bx1 - bx0, by1 - by0], "rozet_r": round(R, 2)}
        print(fmt, meta[fmt])
    (OUT / "varlik.json").write_text(json.dumps(meta, indent=1))


if __name__ == "__main__":
    main()
