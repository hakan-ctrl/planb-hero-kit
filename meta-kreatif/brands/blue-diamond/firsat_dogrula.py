"""Fırsat şablonu doğrulama: referans verisiyle render -> referansla yan yana + fark haritası + yakın plan.
  python firsat_dogrula.py  -> out/firsat/..."""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parents[1]))
from build_sheets import sheet  # noqa: E402
from render import render  # noqa: E402

OUT = HERE / "out" / "firsat"
OUT.mkdir(parents=True, exist_ok=True)
T = json.loads((HERE / "sablon_firsat.json").read_text(encoding="utf-8"))
REF_DATA = {"urun": "0,70 ct Tektaş", "price": 73990, "old_price": 75990}
SHIFT = {"1x1": 0, "4x5": 0, "9x16": -60}


def ref_shifted(fmt):
    a = np.asarray(Image.open(HERE / "referans" / "firsat" / f"firsat_{fmt}.jpg").convert("RGB"))
    k = -SHIFT[fmt]
    if k:
        a = np.concatenate([a[k:], a[-1:-k - 1:-1]], 0)
    return Image.fromarray(a)


if __name__ == "__main__":
    L = ImageFont.truetype("/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf", 22)
    pairs, titles, zooms = [], [], []
    for fmt in ("1x1", "4x5", "9x16"):
        img, rep = render(T, fmt, REF_DATA, {}, HERE)
        img = img.convert("RGB")
        img.save(OUT / f"test_{fmt}.png")
        ref = ref_shifted(fmt)
        diff = np.asarray(ImageChops.difference(img, ref).convert("L")).astype(float)
        print(fmt, "ortalama fark", round(diff.mean(), 2), [r for r in rep if r.get("slot") in ("urun", "price_row")],
              [r for r in rep if "uyari" in r] or "")
        pairs += [ref, img]
        titles += [f"Referans {fmt}", f"Şablon {fmt}"]
        # yakın plan: başlık ve fiyat bölgesi referans / şablon alt alta
        o = json.loads((HERE / "referans" / "firsat" / "olcum.json").read_text())[fmt]
        dy = SHIFT[fmt]
        bands = [(150, min(o["head_light"][1], o["head_bold"][1]) + dy - 25, 930, max(o["head_light"][3], o["head_bold"][3]) + dy + 20),
                 (200, o["redbox"][1] + dy - 15, 880, o["logo"][3] + dy + 12)]
        for b in bands:
            r, t = ref.crop(b), img.crop(b)
            z = Image.new("RGB", (r.width + 120, r.height * 2 + 6), "white")
            d = ImageDraw.Draw(z)
            z.paste(r, (120, 0)); z.paste(t, (120, r.height + 6))
            d.text((8, r.height // 2 - 12), f"REF {fmt}", font=L, fill=(150, 0, 0))
            d.text((8, r.height + r.height // 2 - 6), "ŞABLON", font=L, fill=(0, 90, 160))
            zooms.append(z)
    sheet(pairs, titles, 0.36, 2, OUT / "pano_referans_sablon.png")
    W = max(z.width for z in zooms)
    Z = Image.new("RGB", (W, sum(z.height + 14 for z in zooms)), (230, 230, 230))
    y = 0
    for z in zooms:
        Z.paste(z, (0, y)); y += z.height + 14
    Z.save(OUT / "pano_yakin.png")
    print("ok")
