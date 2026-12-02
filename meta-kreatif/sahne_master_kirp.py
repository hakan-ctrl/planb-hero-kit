"""Hazır AI master'ı (ürün + saten zemin tek görselde) şablonun ürün alanına göre 3 formata kırpar; is_isle --sahne klasörü üretir.
Ürün dekupe edilmez: zemin ve ürün AI'dan olduğu gibi gelir. Master kanvası dar kalırsa kenarlar yansıtılıp bulanıklaştırılarak uzatılır.
  python sahne_master_kirp.py --master m.png --sablon <şablon> --kutu x,y,w,h --cikti <dir> [--isilti "fx,fy,boy,cap;..."] [--olcek-carpan 1.0]"""
import argparse, json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

CANVAS = {"1x1": (1080, 1080), "4x5": (1080, 1350), "9x16": (1080, 1920)}


def uzat(img, pad):
    """yansıtmalı uzatma; uzatılan bölge bulanık ve koyulaşan, orijinale yumuşak geçiş"""
    t, b, l, r = pad
    # adım adım yansıt (her adım ≤ 400 px): kenardan uzaktaki ürün yansıtmaya girmez
    ref = img
    kalan = [t, b, l, r]
    while any(kalan):
        adim = [min(k, 400) for k in kalan]
        ref = cv2.copyMakeBorder(ref, *adim, cv2.BORDER_REFLECT)
        kalan = [k - a for k, a in zip(kalan, adim)]
    blur = cv2.GaussianBlur(ref, (0, 0), 35)
    H, W = ref.shape[:2]
    m = np.zeros((H, W), np.float32)
    m[t:t + img.shape[0], l:l + img.shape[1]] = 1
    m = cv2.GaussianBlur(m, (0, 0), 60)
    m[t + 120:t + img.shape[0] - 120, l + 120:l + img.shape[1] - 120] = 1
    out = ref * m[..., None] + blur * (1 - m[..., None])
    # orijinalden uzaklaştıkça koyulaş (vinyet devamı)
    yy, xx = np.mgrid[0:H, 0:W]
    dx = np.maximum(0, np.maximum(l - xx, xx - (l + img.shape[1]))).astype(np.float32)
    dy = np.maximum(0, np.maximum(t - yy, yy - (t + img.shape[0]))).astype(np.float32)
    d = np.sqrt(dx ** 2 + dy ** 2)
    out *= (1 - 0.55 * np.clip(d / 600, 0, 1))[..., None]
    return np.clip(out, 0, 255).astype(np.uint8)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--master", required=True); ap.add_argument("--sablon", required=True)
    ap.add_argument("--kutu", required=True, help="master'da ürün kutusu x,y,w,h (yansıma hariç)")
    ap.add_argument("--cikti", required=True); ap.add_argument("--isilti", default="")
    ap.add_argument("--olcek-carpan", type=float, default=1.0)
    a = ap.parse_args()
    T = json.loads(Path(a.sablon).read_text(encoding="utf-8"))
    UA = T["uretim"]["urun_alani"]
    bx, by, bw, bh = map(float, a.kutu.split(","))
    M = np.asarray(Image.open(a.master).convert("RGB"))
    PAD = 900
    E = uzat(M, (PAD, PAD, PAD, PAD))
    bx, by = bx + PAD, by + PAD
    isilti = [list(map(float, p.split(","))) for p in a.isilti.split(";") if p]
    out = Path(a.cikti); out.mkdir(parents=True, exist_ok=True)
    js = {"formatlar": {}}
    for fmt, (W, H) in CANVAS.items():
        z = UA[fmt]
        s = min(z["max_w"] / bw, z["max_h"] / bh) * a.olcek_carpan
        for k, ad in ((1, f"sahne_{fmt}.png"), (2, f"sahne_{fmt}@2x.png")):
            sk = s * k
            # kanvas → master eşlemesi: ürün altı = taban, ürün ortası = cx
            x0 = bx + bw / 2 - z["cx"] / s
            y0 = by + bh - z["taban"] / s
            A = np.float32([[sk, 0, -x0 * sk], [0, sk, -y0 * sk]])
            plate = cv2.warpAffine(E, A, (W * k, H * k), flags=cv2.INTER_AREA if sk < 1 else cv2.INTER_CUBIC,
                                   borderMode=cv2.BORDER_REFLECT)
            Image.fromarray(plate).save(out / ad)
        kutu = [round(z["cx"] - bw * s / 2), round(z["taban"] - bh * s), round(bw * s), round(bh * s)]
        js["formatlar"][fmt] = {"dosya": f"sahne_{fmt}.png", "dosya_2x": f"sahne_{fmt}@2x.png", "olcek": round(s, 4),
                                "urun_kutusu": kutu, "isilti": isilti}
        print(fmt, "ölçek", round(s, 3), "kutu", kutu)
    (out / "sahne.json").write_text(json.dumps(js, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
