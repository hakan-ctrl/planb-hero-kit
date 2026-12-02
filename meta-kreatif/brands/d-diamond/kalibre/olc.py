"""DD Ekim 26 finallerinde koyu metin satırlarının mürekkep kutuları.
  python olc.py <final.jpg> y0 y1 [esik] [x0 x1]"""
import sys
import numpy as np
from PIL import Image

im = np.asarray(Image.open(sys.argv[1]).convert("RGB")).astype(int)
H, W, _ = im.shape
y0, y1 = int(sys.argv[2]), int(sys.argv[3])
thr = int(sys.argv[4]) if len(sys.argv) > 4 else 110
x0 = int(sys.argv[5]) if len(sys.argv) > 5 else 0
x1 = int(sys.argv[6]) if len(sys.argv) > 6 else W
mx = im.max(2)
dark = (mx < thr)
dark[:, :x0] = False; dark[:, x1:] = False
rows = dark[y0:y1].sum(1)
lines, inl = [], False
for i, v in enumerate(rows):
    if v > 0 and not inl:
        s, inl = i, True
    elif v == 0 and inl:
        lines.append((s + y0, i - 1 + y0)); inl = False
if inl:
    lines.append((s + y0, y1 - 1))
for a, b in lines:
    cols = np.nonzero(dark[a:b + 1].any(0))[0]
    grp, st = [], cols[0]
    for p, q in zip(cols, cols[1:]):
        if q - p > 14:
            grp.append((int(st), int(p))); st = q
    grp.append((int(st), int(cols[-1])))
    print(f"y {a}-{b} (h {b - a + 1})  x {cols.min()}-{cols.max()} (w {cols.max() - cols.min() + 1}) cx {(cols.min() + cols.max()) / 2:.1f}  gruplar {grp}")
