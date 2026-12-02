"""Şablon katmanı ile referans reklam arasındaki öğe bazlı kaymayı (dx, dy) ölçer ve --apply ile şablona yazar.
Yöntem: öğenin bandında referansın beyaz maskesi ile şablon katmanının alfa maskesi arasında
satır/sütun profili çapraz korelasyonu (±20 px)."""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parents[1]))
sys.path.insert(0, str(HERE))
from dogrula import REF_DATA, exact_template  # noqa: E402
from render import render  # noqa: E402

REFS = {"1x1": "ref_1x1.jpg", "4x5": "ref_4x5.jpg", "9x16": "ref_9x16_b.jpg"}
OLC = json.loads((HERE / "referans" / "olcumler.json").read_text())
KEY = {"1x1": "ref_1x1", "4x5": "ref_4x5", "9x16": "ref_9x16_b"}
ELEM = {"headline_1": "h1", "headline_2": "h2", "label": "lab", "price": "pri", "logo": "logo"}


def ref_canvas(fmt):
    im = Image.open(HERE / "referans" / REFS[fmt]).convert("RGB")
    c = Image.new("RGB", (1080, {"1x1": 1080, "4x5": 1350, "9x16": 1920}[fmt]), (0, 20, 50))
    c.paste(im.crop((0, 0, min(im.width, c.width), min(im.height, c.height))), (0, 0))  # kırp/pad, ölçek yok
    return c


def best_shift(p_ref, p_tpl, rng=20):
    best, arg = -1, 0
    for d in range(-rng, rng + 1):
        s = np.roll(p_tpl, d)
        c = float((p_ref * s).sum()) / (np.linalg.norm(p_ref) * np.linalg.norm(s) + 1e-9)
        if c > best:
            best, arg = c, d
    return arg, best


def measure(E, fmt):
    ref = np.asarray(ref_canvas(fmt)).astype(int)
    rw = ((ref > 200).all(2) & ((ref.max(2) - ref.min(2)) < 40)).astype(float)
    layer, _ = render(E, fmt, REF_DATA, {}, HERE, overlay=True)
    ta = (np.asarray(layer.getchannel("A")) > 128).astype(float)
    o = OLC[KEY[fmt]]
    res = {}
    for name, k in ELEM.items():
        y0, y1 = o[k]["ink_top"] - 25, o[k]["ink_bottom"] + 25
        xs = [o[k]["x"][0], o[k].get("x_sag", o[k]["x"])[1]]
        x0, x1 = xs[0] - 25, xs[1] + 25
        R, Tm = rw[y0:y1, x0:x1], ta[y0:y1, x0:x1]
        if name in ("label", "price"):  # ayraç sütununu dışarıda bırak
            cx = 541 - x0
            R[:, cx - 6:cx + 6] = 0; Tm[:, cx - 6:cx + 6] = 0
        dy, cy = best_shift(R.sum(1), Tm.sum(1))
        dx, cxs = best_shift(R.sum(0), Tm.sum(0))
        res[name] = (dx, dy, round(cy, 3), round(cxs, 3))
    return res


def apply(T, fmt, res, only=("headline_1", "headline_2", "label", "price", "logo")):
    for s in T["formats"][fmt]["slots"]:
        f = s.get("field")
        if f in ("headline_1", "headline_2") and f in only:
            s["baseline"] += res[f][1]  # yatay: merkez 540 sabit (fark font şeklinden)
        if s["type"] == "price_block":
            s["label"]["baseline"] += res["label"][1]
            s["price"]["baseline"] += res["price"][1]
        if f == "logo" and "logo" in only:
            s["box"][0] += res["logo"][0]; s["box"][1] += res["logo"][1]


if __name__ == "__main__":
    tp = HERE / "sablon_hero.json"
    T = json.loads(tp.read_text(encoding="utf-8"))
    E = exact_template()
    for fmt in REFS:
        res = measure(E, fmt)
        print(fmt, {k: f"dx={v[0]:+d} dy={v[1]:+d} (korelasyon y {v[2]}, x {v[3]})" for k, v in res.items()})
        if "--apply" in sys.argv:
            apply(T, fmt, res)
    if "--apply" in sys.argv:
        tp.write_text(json.dumps(T, ensure_ascii=False, indent=2), encoding="utf-8")
        print("şablona yazıldı")
