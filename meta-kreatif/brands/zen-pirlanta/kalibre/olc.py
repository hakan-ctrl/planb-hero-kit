"""Zen Ekim 26 finallerinde beyaz metin satırlarının mürekkep kutuları (kalibrasyon girdisi).
  python olc.py <final.jpg> [y0 y1]"""
import sys
import numpy as np
from PIL import Image

im = np.asarray(Image.open(sys.argv[1]).convert("RGB")).astype(int)
H, W, _ = im.shape
y0 = int(sys.argv[2]) if len(sys.argv) > 2 else 0
y1 = int(sys.argv[3]) if len(sys.argv) > 3 else H
r, g, b = im[..., 0], im[..., 1], im[..., 2]
white = (r > 175) & (g > 175) & (b > 175) & (np.abs(r - b) < 40)
redd = (r > 150) & (g < 70) & (b < 90)
rows = white[y0:y1].sum(1)
lines, inl = [], False
for i, v in enumerate(rows):
    if v > 0 and not inl:
        s, inl = i, True
    elif v == 0 and inl:
        lines.append((s + y0, i - 1 + y0)); inl = False
if inl:
    lines.append((s + y0, y1 - 1))
for a, bb in lines:
    if bb - a < 3:
        continue
    cols = np.nonzero(white[a:bb + 1].any(0))[0]
    # kelime grupları: 18px'ten büyük boşluk
    grp, st = [], cols[0]
    for p, q in zip(cols, cols[1:]):
        if q - p > 18:
            grp.append((st, p)); st = q
    grp.append((st, cols[-1]))
    print(f"y {a}-{bb} (h {bb - a + 1})  x {cols.min()}-{cols.max()} (w {cols.max() - cols.min() + 1}) cx {(cols.min() + cols.max()) / 2:.1f}  gruplar {grp}")
