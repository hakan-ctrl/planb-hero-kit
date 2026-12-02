"""Zen sahnesinde zemini açar, yüzüğe dokunmaz (Sahip, 17 Eki 2026: "zen arkaplan rengini %15 kadar aç çok koyu
olmuş"; kredisiz).
Saten neredeyse siyah (L* ≈ 1-2): doğrusal ışıkta kazanç uygulanır, yalnız koyu zemin piksellerinde (Y < 0,12,
yumuşak geçiş); parlak saten kıvrımları ve yüzük korunur. Yüzük maskesi: ISNet maskesinin nötr veya parlak kısmı
(yüzük içinden görünen saten açılır). kazanç 2,4: görünür ama koyu-premium kalan açıklık (1,6 / 2,4 / 3,4 denendi).
  python zemin_ac.py --surum v1 [--kazanc 2.4]  ->  urunler/3001692055/ai_sahne_<v>_acik/master.png
  Başka ürün: --kaynak <master.png ve sahne/_alfa.png içeren klasör (ai_sahne_hazirla çıktısı)> --cikti <klasör>"""
import argparse
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

Z = Path(__file__).resolve().parent.parent
U = Z / "urunler" / "3001692055"


def srgb2lin(a):
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)


def lin2srgb(l):
    l = np.clip(l, 0, 1)
    return np.where(l <= 0.0031308, l * 12.92, 1.055 * l ** (1 / 2.4) - 0.055)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--surum", default="v1")
    ap.add_argument("--kazanc", type=float, default=2.4)
    ap.add_argument("--kaynak")
    ap.add_argument("--cikti")
    a = ap.parse_args()
    src = Path(a.kaynak) if a.kaynak else U / f"ai_sahne_{a.surum}_kaidesiz"
    out = Path(a.cikti) if a.cikti else U / f"ai_sahne_{a.surum}_acik"
    out.mkdir(parents=True, exist_ok=True)
    rgb = np.asarray(Image.open(src / "master.png").convert("RGB"))
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).astype(np.float32)
    L = lab[..., 0] * 100 / 255
    C = np.hypot(lab[..., 1] - 128, lab[..., 2] - 128)
    m = np.asarray(Image.open(src / "sahne" / "_alfa.png").convert("L")) > 128
    yuzuk = (m & ((C < 10) | (L > 25))).astype(np.uint8)
    koru = cv2.GaussianBlur(cv2.dilate(yuzuk, np.ones((7, 7), np.uint8)).astype(np.float32), (0, 0), 2)
    lin = srgb2lin(rgb.astype(np.float32) / 255)
    Y = lin @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    w = cv2.GaussianBlur(np.clip((0.12 - Y) / 0.08, 0, 1), (0, 0), 2) * (1 - koru)
    res = lin2srgb(lin * (1 + (a.kazanc - 1) * w[..., None]))
    Image.fromarray((res * 255 + 0.5).astype(np.uint8)).save(out / "master.png", compress_level=3)
    url = (src / "master_url.txt").read_text().strip() if (src / "master_url.txt").exists() else str(src / "master.png")
    (out / "master_url.txt").write_text(url + f" (zemin açıldı, kazanç {a.kazanc})\n")
    print(out)


if __name__ == "__main__":
    main()
