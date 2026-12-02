"""'Son 90 Gün' fırsat şablonu: referans reklamdan öğe ölçümü (3 format) -> referans/firsat/olcum.json"""
import json
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).parent
REF = HERE / "referans" / "firsat"
BANDS = {  # kaba dikey bantlar (beyaz satır bantlarından): başlık, kırmızı kutu, fiyat, logo
    "1x1": {"head": (90, 195), "box": (740, 800), "price": (805, 890), "logo": (930, 1030), "badge": (190, 420)},
    "4x5": {"head": (115, 240), "box": (925, 990), "price": (995, 1080), "logo": (1145, 1268), "badge": (310, 545)},
    "9x16": {"head": (365, 465), "box": (1018, 1078), "price": (1082, 1160), "logo": (1215, 1316), "badge": (555, 760)},
}


def load(fmt):
    return np.asarray(Image.open(REF / f"firsat_{fmt}.jpg").convert("RGB")).astype(int)


def white(a):
    return (a.min(2) > 150) & ((a.max(2) - a.min(2)) < 50)


def red(a):
    return (a[..., 0] > 110) & (a[..., 1] < 70) & (a[..., 2] < 80)


def segments(prof, min_gap):
    on = np.where(prof > 0)[0]
    if not len(on):
        return []
    segs, s, p = [], on[0], on[0]
    for x in on[1:]:
        if x - p > min_gap:
            segs.append([int(s), int(p)]); s = x
        p = x
    segs.append([int(s), int(p)])
    return segs


def ink(mask, x0, x1, y0, y1):
    m = mask[y0:y1, x0:x1]
    ys, xs = np.where(m)
    return [int(x0 + xs.min()), int(y0 + ys.min()), int(x0 + xs.max()), int(y0 + ys.max())]


def measure(fmt):
    a = load(fmt)
    W = a.shape[1]
    B = BANDS[fmt]
    wm, rm = white(a), red(a)
    out = {"size": [W, a.shape[0]]}
    # başlık: kelimeler (sütun boşluğu > 12px); son kelime = kalın koşu
    y0, y1 = B["head"]
    words = segments(wm[y0:y1].sum(0), 12)
    out["head_words"] = words
    out["head_light"] = ink(wm, words[0][0], words[-2][1] + 1, y0, y1)
    out["head_bold"] = ink(wm, words[-1][0], words[-1][1] + 1, y0, y1)
    # kırmızı kutu
    y0, y1 = B["box"]
    rows = np.where(rm[y0:y1].sum(1) > 150)[0] + y0
    cols = np.where(rm[rows.min():rows.max() + 1].sum(0) > (rows.max() - rows.min()) * 0.5)[0]
    out["redbox"] = [int(cols.min()), int(rows.min()), int(cols.max()), int(rows.max())]
    out["redbox_rgb"] = [int(v) for v in np.median(a[rows.min() + 2:rows.min() + 6, cols.min() + 2:cols.min() + 12].reshape(-1, 3), 0)]
    # fiyat satırı: eski (sol) + güncel (sağ), çizgi kırmızı
    y0, y1 = B["price"]
    segs = segments(wm[y0:y1].sum(0), 28)
    out["price_segs"] = segs
    old = ink(wm, segs[0][0], segs[0][1] + 1, y0, y1)
    cur = ink(wm, segs[-1][0], segs[-1][1] + 1, y0, y1)
    out["old"], out["cur"] = old, cur
    sr = rm[y0:y1, old[0] - 20:old[2] + 20]
    rr = np.where(sr.sum(1) > (old[2] - old[0]) * 0.5)[0]
    rc = np.where(sr[rr.min():rr.max() + 1].sum(0) > 0)[0]
    out["strike"] = [int(old[0] - 20 + rc.min()), int(y0 + rr.min()), int(old[0] - 20 + rc.max()), int(y0 + rr.max())]
    ys = slice(y0 + rr.min(), y0 + rr.max() + 1)
    out["strike_rgb"] = [int(v) for v in np.median(a[ys, old[0] + 5:old[2] - 5][rm[ys, old[0] + 5:old[2] - 5]].reshape(-1, 3), 0)]
    # logo
    y0, y1 = B["logo"]
    cols = np.where(wm[y0:y1].sum(0) > 0)[0]
    out["logo"] = ink(wm, int(cols.min()), int(cols.max()) + 1, y0, y1)
    # rozet: iç beyaz disk merkezi + yarıçap
    y0, y1 = B["badge"]
    sub = wm[y0:y1, 700:]
    from scipy import ndimage
    lab, n = ndimage.label(sub)
    sizes = ndimage.sum(sub, lab, range(1, n + 1))
    k = int(np.argmax(sizes)) + 1
    ys_, xs_ = np.where(lab == k)
    cy, cx = ys_.mean() + y0, xs_.mean() + 700
    r_in = ((xs_.max() - xs_.min()) + (ys_.max() - ys_.min())) / 4
    out["badge_inner"] = [round(cx, 1), round(cy, 1), round(r_in, 1)]
    # dış kenar: merkezden yatay/dikey 4 yönde lacivert -> zemin geçişi (mavi kanal düşüşü)
    radii = []
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        prof = []
        for r in range(int(r_in) + 5, int(r_in * 2.2)):
            x, y = int(round(cx + dx * r)), int(round(cy + dy * r))
            prof.append((r, a[y, x]))
        # lacivert rozet zemini: B kanalı yüksek & beyaz değil; son "rozet" pikselini bul
        bvals = np.array([p[1][2] for p in prof]); rs = np.array([p[0] for p in prof])
        ref_b = np.median(bvals[: len(bvals) // 3])
        edge = rs[np.where(bvals > ref_b * 0.75)[0].max()]
        radii.append(int(edge))
    out["badge_outer_r"] = radii
    return out


if __name__ == "__main__":
    res = {f: measure(f) for f in BANDS}
    (REF / "olcum.json").write_text(json.dumps(res, indent=1))
    for f, r in res.items():
        print(f, json.dumps(r))
