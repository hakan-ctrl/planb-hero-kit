"""Yeni zemin adaylarının ön izlemesi: zemin + ürün (AI sahnesinden dekupe) + yumuşak temas gölgesi + şablonun metin katmanı.
Yalnız karar için; üretim hattı değildir (asıl şablon kilitli, zemin değişikliği Sahip onayıyla yapılır).
  python onizleme.py --urun <urunler/kod> --sahne-dir ai_sahne/sahne --format 4x5 --cikti onizleme/"""
import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from render import CANVAS, render  # noqa: E402

BD = ROOT / "brands" / "blue-diamond"
ZEMINLER = ["z1_saten_dalga", "z2_spot", "z3_pencere_isigi", "z4_ipek_kontra", "z5_kostik"]


def zemin_kirp(z: Image.Image, fmt: str, urun_cy: float) -> Image.Image:
    W, H = CANVAS[fmt]
    k = W / z.width
    zz = z.resize((W, round(z.height * k)), Image.LANCZOS)
    hedef = 0.42 * zz.height  # zeminin ürün bölgesi (üstten %35-50)
    top = int(np.clip(hedef - urun_cy, 0, zz.height - H))
    return zz.crop((0, top, W, top + H))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--urun", required=True)
    ap.add_argument("--sahne-dir", default="ai_sahne/sahne")
    ap.add_argument("--format", default="4x5")
    ap.add_argument("--cikti", required=True)
    ap.add_argument("--zeminler", default=",".join(ZEMINLER), help="virgülle zemin adları (master/<ad>.png)")
    a = ap.parse_args()
    U = BD / "urunler" / a.urun
    sd = U / a.sahne_dir
    S = json.loads((sd / "sahne.json").read_text(encoding="utf-8"))
    data = json.loads((U / "is_yuzuk" / "is.json").read_text(encoding="utf-8"))
    T = json.loads((BD / "sablon_ekim26_yuzuk.json").read_text(encoding="utf-8"))
    fmt = a.format
    W, H = CANVAS[fmt]
    x0, y0, rw, rh = S["urun_master"]
    hazir = Image.open(sd / "_master_hazir.png").convert("RGB")
    alfa = Image.open(sd / "_alfa.png").convert("L")
    cut = hazir.crop((x0, y0, x0 + rw, y0 + rh)).convert("RGBA")
    cut.putalpha(alfa.crop((x0, y0, x0 + rw, y0 + rh)))
    F = S["formatlar"][fmt]
    ux, uy, uw, uh = F["urun_kutusu"]
    cut = cut.resize((uw, uh), Image.LANCZOS)
    layer, _ = render(T, fmt, data, {}, BD, overlay=True)
    out = Path(a.cikti)
    out.mkdir(parents=True, exist_ok=True)
    for z in a.zeminler.split(","):
        bg = zemin_kirp(Image.open(BD / "zemin_calisma" / "master" / f"{z}.png").convert("RGB"), fmt, uy + uh * 0.6)
        can = bg.convert("RGBA")
        # temas gölgesi: ürün tabanında yumuşak elips
        sh = Image.new("L", (W, H), 0)
        m = np.zeros((H, W), np.uint8)
        cv2.ellipse(m, (int(ux + uw / 2), int(uy + uh * 0.97)), (int(uw * 0.42), int(uh * 0.05)), 0, 0, 360, 150, -1)
        sh = Image.fromarray(m).filter(ImageFilter.GaussianBlur(uw * 0.035))
        dark = Image.new("RGBA", (W, H), (0, 4, 16, 255))
        dark.putalpha(sh)
        can.alpha_composite(dark)
        can.alpha_composite(cut, (ux, uy))
        can.alpha_composite(layer)
        can.convert("RGB").save(out / f"{a.urun}_{z}_{fmt}.jpg", quality=92)
    print(out)


if __name__ == "__main__":
    main()
