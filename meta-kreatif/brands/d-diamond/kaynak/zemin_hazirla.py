"""DD Ekim 26 finallerinden metinsiz sahne plakası (önizleme, doğrulama ve AI stil referansı; kredisiz).
Maske: başlık ve alt blok bölgesindeki koyu yazı pikselleri + beyaz hap kutusu ve gölgesi + logo.
Doldurma: düz ön doldurma (Telea) + LaMa + temiz bölgeden gren (Zen ile aynı yöntem).
  1:1 <- dd1_1080, 4:5 <- dd1, 9:16 <- dd1_reels
  python zemin_hazirla.py  ->  ../firsat/zemin_{fmt}.png + _maske_{fmt}.png"""
import sys
from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort
from PIL import Image

HERE = Path(__file__).resolve().parent
D = HERE.parent
sys.path.insert(0, str(D.parent / "zen-pirlanta" / "kaynak"))
from zemin_hazirla import doldur  # noqa: E402

LAMA = Path("/home/claude/models/lama_fp32.onnx")
# format: kaynak, başlık bandı (y0,y1), alt blok bandı (y0,y1), hap kutusu (x0,y0,x1,y1), temiz gren bölgesi
KAYNAK = {
    "1x1": ("dd1_1080.jpg", (55, 205), (772, 1015), (163, 678, 917, 762), (20, 300, 150, 600)),
    "4x5": ("dd1.jpg", (100, 260), (1003, 1285), (125, 900, 934, 992), (20, 400, 150, 800)),
    "9x16": ("dd1_reels.jpg", (235, 385), (995, 1262), (196, 910, 883, 990), (20, 500, 150, 850)),
}


def maske(a, bas, alt, hap):
    H, W, _ = a.shape
    mx = a.max(2).astype(np.int32)
    par = []
    m = np.zeros((H, W), np.uint8)
    m[bas[0]:bas[1]] = mx[bas[0]:bas[1]] < 190
    par.append(cv2.dilate(m, np.ones((13, 13), np.uint8)))
    m = np.zeros((H, W), np.uint8)
    x0, y0, x1, y1 = hap
    m[y0:y1, x0:x1] = 1  # hap + gölge
    par.append(m)
    m = np.zeros((H, W), np.uint8)
    m[alt[0]:alt[1]] = mx[alt[0]:alt[1]] < 190  # ürün adı, fiyat, logo
    par.append(cv2.dilate(m, np.ones((13, 13), np.uint8)))
    return par


def main():
    so = ort.SessionOptions(); so.enable_cpu_mem_arena = False
    sess = ort.InferenceSession(str(LAMA), so, providers=["CPUExecutionProvider"])
    out = D / "firsat"
    for fmt, (src, bas, alt, hap, tz) in KAYNAK.items():
        im = Image.open(D / "referans" / "meta_ekim26" / src).convert("RGB")
        a = np.asarray(im)
        p = maske(a, bas, alt, hap)
        Image.fromarray((np.maximum.reduce(p) * 255).astype(np.uint8)).save(out / f"_maske_{fmt}.png")
        x0, y0, x1, y1 = tz
        doldur(im, p, sess, a[y0:y1, x0:x1].astype(np.float32)).save(out / f"zemin_{fmt}.png")
        print(fmt)


if __name__ == "__main__":
    main()
