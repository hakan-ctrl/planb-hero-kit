"""Fırsat şablonu kalibrasyonu (render motoruyla birebir aynı çizim):
boyut = referans mürekkep YÜKSEKLİĞİ, harf aralığı = referans mürekkep GENİŞLİĞİ, konum = yumuşak maske korelasyonu.
Font değişince (gerçek BD fontları) yeniden çalıştırılır:  python firsat_kalibre.py  -> firsat/kalibrasyon.json"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parents[1]))
from render import Fonts, draw_text_line, line_ink  # noqa: E402

OLC = json.loads((HERE / "referans" / "firsat" / "olcum.json").read_text())
ROLES = {"light": ("head_light", "0,70 ct", "head_light"), "bold": ("head_bold", "Tektaş", "head_bold"),
         "cur": ("price", "73.990 TL", "cur"), "old": ("price_old", "75.990 TL", "old")}
# başlıkta boyut tam mürekkep yüksekliğinden değil (virgül/çengel/yükselen font farkı) referans glif
# yüksekliğinden: 'T' büyük harf yüksekliği ölçülür, '0' rakamı aynı yükseklikte (4:5'te ikisi de 80px)
GLIF = json.loads((HERE / "referans" / "firsat" / "glif.json").read_text())
XH = json.loads((HERE / "referans" / "firsat" / "xh.json").read_text())
# boyut = (x-yüksekliği eşleşen boyut + büyük harf/rakam yüksekliği eşleşen boyut) / 2: yer tutucu fontun oranları
# referanstan farklı; ikisinin ortası hem algılanan büyüklüğü hem rakam boyunu dengeler, harf aralığı doğal kalır
PROBES = {"light": (("c", "xh_light"), ("0", "cap")), "bold": (("a", "xh_bold"), ("T", "cap"))}


def soft(ref, box, pad):
    x0, y0, x1, y1 = box
    sub = ref[y0 - pad:y1 + pad + 1, x0 - pad:x1 + pad + 1]
    bg = np.percentile(sub, 30)
    return np.clip((sub - bg) / (250 - bg), 0, 1)


def draw(fonts, key, size, text, tr):
    f = fonts.get(key, size)
    st = fonts.stroke(key, size)
    W, H = int(f.getlength(text) + abs(tr) * len(text) + size * 2), int(size * 2.4)
    im = Image.new("L", (W, H), 0)
    P0, B0 = size * 0.5, size * 1.6
    draw_text_line(ImageDraw.Draw(im), (P0, B0), text, f, 255, tr, st)
    m = np.asarray(im).astype(float) / 255
    ys, xs = np.where(m > 0.3)
    return m, (xs.min(), ys.min()), (P0, B0)


def size_for(fonts, key, probe, th):
    lo, hi = 8, 300
    while lo < hi:
        mid = (lo + hi + 1) // 2
        (x0, t, x1, b), _ = line_ink(fonts.get(key, mid), probe, 0, fonts.stroke(key, mid))
        lo, hi = (mid, hi) if b - t <= th else (lo, mid - 1)
    return lo


def fit(fonts, key, text, box, ref, pad=6, probes=None):
    th, tw = box[3] - box[1] + 1, box[2] - box[0] + 1
    if probes:
        lo = round(sum(size_for(fonts, key, g, h) for g, h in probes) / len(probes))
    else:
        lo = size_for(fonts, key, text, th)
    R = soft(ref, box, pad)
    best = None
    for s in ((lo,) if probes else (lo, lo + 1)):
        f = fonts.get(key, s)
        (x0, t, x1, b), _ = line_ink(f, text, 1e-9, fonts.stroke(key, s))  # harf harf (çizimle aynı yol)
        tr = (tw - (x1 - x0)) / (len(text) - 1)
        tr = tr if abs(tr) > 1e-6 else 1e-6
        m, (rx, ry), (P0, B0) = draw(fonts, key, s, text, tr)
        for dy in range(-4, 5):
            for dx in range(-4, 5):
                ys, xs = ry - pad + dy, rx - pad + dx
                M = m[ys:ys + R.shape[0], xs:xs + R.shape[1]]
                if ys < 0 or xs < 0 or M.shape != R.shape:
                    continue
                c = float((R * M).sum() / (np.sqrt((R * R).sum() * (M * M).sum()) + 1e-9))
                if best is None or c > best["corr"]:
                    pen = box[0] - (rx - P0) - dx
                    base = box[1] - (ry - B0) - dy
                    adv = line_ink(f, text, tr, fonts.stroke(key, s))[1]
                    best = {"corr": round(c, 4), "size": s, "tracking": round(tr * 1000 / s, 1),
                            "pen_x": round(pen, 1), "baseline": round(base, 1), "adv": round(adv, 1)}
    return best


def kalibre(T):
    fonts = Fonts(T["fonts"], HERE)
    out = {}
    for fmt, o in OLC.items():
        ref = np.asarray(Image.open(HERE / "referans" / "firsat" / f"firsat_{fmt}.jpg").convert("L")).astype(float)
        g = GLIF[fmt]
        h = {"cap": g["bold_base"] - g["T_top"] + 1, **XH[fmt]}
        out[fmt] = {r: fit(fonts, key, text, o[box], ref,
                           probes=[(gl, h[k]) for gl, k in PROBES[r]] if r in PROBES else None)
                    for r, (key, text, box) in ROLES.items()}
    return out


if __name__ == "__main__":
    T = json.loads((HERE / "sablon_firsat.json").read_text(encoding="utf-8"))
    res = kalibre(T)
    (HERE / "firsat" / "kalibrasyon.json").write_text(json.dumps(res, indent=1))
    for fmt, r in res.items():
        print(fmt, json.dumps(r))
