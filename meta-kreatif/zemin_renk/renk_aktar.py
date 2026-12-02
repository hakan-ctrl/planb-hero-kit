"""Zemin kütüphanesini yeniden üretmeden başka markanın renk dünyasına taşır (kredisiz).
Kaynak zeminin ışık yapısı (LAB L) korunur; renk, hedef markanın referans görselinden çıkarılan
L -> renk eğrisiyle (gradient map) verilir. L aralığı hedefin yüzdeliklerine eşlenir.
  python renk_aktar.py --kaynak z.png --ref ref.jpg --ref-kutu x0,y0,x1,y1[;...] --cikti out.png [--L-yuzdelik 2,99.5]"""
import argparse

import cv2
import numpy as np
from PIL import Image


def lut_cikar(ref: np.ndarray, kutular):
    lab = cv2.cvtColor(ref, cv2.COLOR_RGB2LAB).astype(np.float32)
    px = np.concatenate([lab[y0:y1, x0:x1].reshape(-1, 3) for x0, y0, x1, y1 in kutular])
    L = px[:, 0]
    lo, hi = np.percentile(L, 1), np.percentile(L, 99.7)
    bins = np.linspace(lo, hi, 33)
    xs, A, B = [], [], []
    for b0, b1 in zip(bins, bins[1:]):
        sel = (L >= b0) & (L < b1)
        if sel.sum() > 30:
            xs.append((b0 + b1) / 2); A.append(np.median(px[sel, 1])); B.append(np.median(px[sel, 2]))
    return np.array(xs), np.array(A), np.array(B), (lo, hi)


def aktar(src: np.ndarray, lut, yuzdelik=(1.0, 99.7)):
    xs, A, B, (rlo, rhi) = lut
    lab = cv2.cvtColor(src, cv2.COLOR_RGB2LAB).astype(np.float32)
    L = lab[..., 0]
    slo, shi = np.percentile(L, yuzdelik[0]), np.percentile(L, yuzdelik[1])
    Ln = np.clip((L - slo) / max(1e-3, shi - slo), 0, 1.05)
    Lt = rlo + Ln * (rhi - rlo)
    a = np.interp(Lt, xs, A)
    b = np.interp(Lt, xs, B)
    out = np.stack([np.clip(Lt, 0, 255), a, b], -1).astype(np.uint8)
    return cv2.cvtColor(out, cv2.COLOR_LAB2RGB)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kaynak", required=True)
    ap.add_argument("--ref", required=True)
    ap.add_argument("--ref-kutu", required=True)
    ap.add_argument("--cikti", required=True)
    ap.add_argument("--L-yuzdelik", default="1,99.7")
    a = ap.parse_args()
    ref = np.asarray(Image.open(a.ref).convert("RGB"))
    kut = [tuple(int(v) for v in k.split(",")) for k in a.ref_kutu.split(";")]
    lut = lut_cikar(ref, kut)
    src = np.asarray(Image.open(a.kaynak).convert("RGB"))
    p = tuple(float(v) for v in a.L_yuzdelik.split(","))
    Image.fromarray(aktar(src, lut, p)).save(a.cikti)


if __name__ == "__main__":
    main()
