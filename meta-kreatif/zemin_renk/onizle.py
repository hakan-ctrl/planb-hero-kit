"""Marka zemin kütüphanesi ön izlemesi: zemin + yüzük (ajans finalinin metinsiz plakasından ISNet ile dekupe) +
yumuşak temas gölgesi + şablonun metin katmanı. Yalnız seçim için; üretim hattı değildir.
  python onizle.py --marka zen|dd [--format 4x5]  ->  brands/<marka>/zemin_calisma/onizleme/*.jpg + _sheet.jpg"""
import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from render import CANVAS, render  # noqa: E402
from marka_zemin import MARKA, ZEMINLER  # noqa: E402

GOLGE = {"zen": (6, 1, 2), "dd": (110, 90, 40)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--marka", required=True, choices=list(MARKA))
    ap.add_argument("--format", default="4x5")
    a = ap.parse_args()
    B = ROOT / "brands" / MARKA[a.marka]["klasor"]
    fmt = a.format
    W, H = CANVAS[fmt]
    T = json.loads((B / "sablon_ekim26_yuzuk.json").read_text(encoding="utf-8"))
    data = json.loads((B / "kalibre" / "test" / "veri.json").read_text(encoding="utf-8"))
    layer, _ = render(T, fmt, data, {}, B, overlay=True)
    plaka = Image.open(B / "firsat" / f"zemin_{fmt}.png").convert("RGB")
    from rembg import new_session, remove
    m = np.asarray(remove(plaka, session=new_session("isnet-general-use"), only_mask=True, post_process_mask=True))
    cut = plaka.convert("RGBA")
    cut.putalpha(Image.fromarray(m))
    ys, xs = np.nonzero(m > 128)
    x0, x1, y1 = xs.min(), xs.max(), ys.max()
    out = B / "zemin_calisma" / "onizleme"
    out.mkdir(parents=True, exist_ok=True)
    ims = []
    for z in ZEMINLER:
        zm = Image.open(B / "zemin_calisma" / "master" / f"{z}.png").convert("RGB")
        k = W / zm.width
        zz = zm.resize((W, round(zm.height * k)), Image.LANCZOS)
        top = int(np.clip(0.42 * zz.height - (y1 - (y1 - ys.min()) * 0.4), 0, zz.height - H))
        can = zz.crop((0, top, W, top + H)).convert("RGBA")
        sh = np.zeros((H, W), np.uint8)
        cv2.ellipse(sh, (int((x0 + x1) / 2), int(y1 - 4)), (int((x1 - x0) * 0.42), int((x1 - x0) * 0.05)), 0, 0, 360, 150, -1)
        shi = Image.fromarray(sh).filter(ImageFilter.GaussianBlur((x1 - x0) * 0.035))
        d = Image.new("RGBA", (W, H), (*GOLGE[a.marka], 255))
        d.putalpha(shi)
        can.alpha_composite(d)
        can.alpha_composite(cut)
        can.alpha_composite(layer)
        p = out / f"{z}_{fmt}.jpg"
        can.convert("RGB").save(p, quality=90)
        ims.append(can.convert("RGB"))
        print(p.name)
    hh = 700
    ims = [i.resize((round(i.width * hh / i.height), hh), Image.LANCZOS) for i in ims]
    sheet = Image.new("RGB", (sum(i.width for i in ims) + 10 * (len(ims) - 1), hh), "white")
    x = 0
    for i in ims:
        sheet.paste(i, (x, 0)); x += i.width + 10
    sheet.save(out / f"_sheet_{fmt}.jpg", quality=88)


if __name__ == "__main__":
    main()
