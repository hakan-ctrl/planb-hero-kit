"""Kolye zincirini kanvas üstüne uzatır (Kasım setindeki kural, 28 Eki 2026; Diamond Friday için yeniden yazıldı 12 Kas 2026).
Ürün yerleşimi değişmez: zincir ürün kutusunun üstünden kadraj tepesine kadar, iki kolun kendi eğimiyle devam eder.
Yukarı doğru silikleşir (tepede %18), yazı bandında ek %35 kısılır, yazı piksellerinin altında kalır.
Statik: yeni PNG/JPG. Video: aynı katman ffmpeg overlay ile her kareye (zemin sabit, ışıltı yalnız taşta).
  python kolye_zincir_uzat.py <is_klasoru> <ad> [--bant 70] [--yama 22]"""
import argparse, json, subprocess
from pathlib import Path

import cv2
import numpy as np
from PIL import Image


def kol(al, x0, x1, t, bant):
    """bir kolun (yarım) üst bandı: ağırlık merkezleri ile eğim (dx/dy, aşağı doğru)"""
    sat = []
    for y in range(t, min(al.shape[0], t + bant)):
        w = al[y, x0:x1]
        if w.sum() > 0.8: sat.append((y, x0 + (w * np.arange(x1 - x0)).sum() / w.sum()))
    if len(sat) < 6: return None
    s = np.array(sat); k, c = np.polyfit(s[:, 0], s[:, 1], 1)
    return k, c, int(s[0, 0])


def katman(statik, dek, kutu, bant, yama):
    W, H = statik.size
    x, ytop, w, h = kutu
    u = dek.resize((w, h), Image.LANCZOS); U = np.asarray(u).astype(np.float32)
    al = U[..., 3] / 255
    t = int(np.nonzero(al.max(1) > 0.15)[0][0])
    L = np.zeros((H, W, 4), np.float32)
    orta = w // 2
    for (a, b) in ((0, orta), (orta, w)):
        r = kol(al, a, b, t, bant)
        if r is None: continue
        k, c, ys = r
        # yama: kolun üstten 'yama' satırı, kolun çevresinden dar şerit
        yy = slice(ys, ys + yama)
        xc = c + k * (ys + yama / 2)
        xa, xb = int(max(0, xc - 10)), int(min(w, xc + 11))
        P = U[yy, xa:xb].copy()
        P[..., 3] *= (al[yy, xa:xb] > 0.05)
        ph = P.shape[0]
        i = 1
        while True:
            yk = ytop + ys - ph * i          # kanvas y (yama üstü)
            if yk + ph <= 0: break
            dx = -k * ph * i                # yukarı çıktıkça eğim yönünde kayar
            xk = x + xa + dx
            ix = int(round(xk)); fx = xk - ix
            # alt-piksel kaydırma
            M = np.float32([[1, 0, fx], [0, 1, 0]])
            Q = cv2.warpAffine(P, M, (P.shape[1] + 1, ph), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
            y0, y1 = max(0, yk), min(H, yk + ph); x0, x1 = max(0, ix), min(W, ix + Q.shape[1])
            if y1 > y0 and x1 > x0:
                q = Q[y0 - yk:y1 - yk, x0 - ix:x1 - ix]
                hed = L[y0:y1, x0:x1]
                yeni = q[..., 3:4] / 255 > hed[..., 3:4] / 255
                L[y0:y1, x0:x1] = np.where(yeni, q, hed)
            i += 1
    # silikleşme: birleşimde 1, kadraj tepesinde 0.18
    yb = ytop + t
    f = 0.18 + 0.82 * np.clip(np.arange(H) / max(1, yb), 0, 1)
    A = L[..., 3] / 255 * f[:, None]
    # yazı: parlak pikseller ve çevresi; yazı satırlarında ek %35
    S = np.asarray(statik.convert("RGB")).astype(np.float32)
    yazi = (S.min(2) > 150).astype(np.uint8); yazi[yb:] = 0
    yazi = cv2.dilate(yazi, np.ones((5, 5), np.uint8))
    satir = cv2.dilate((yazi.max(1) > 0).astype(np.uint8)[:, None], np.ones((25, 1), np.uint8))[:, 0]
    A = A * (1 - yazi) * np.where(satir > 0, 0.65, 1.0)[:, None]
    # birleşim: ürünün kendi zinciriyle üst üste binmesin (ürün kutusunun içi zaten üründe)
    A[yb + 1:] = 0
    L[..., 3] = A * 255
    return Image.fromarray(np.clip(L, 0, 255).astype(np.uint8), "RGBA")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("klasor"); ap.add_argument("ad")
    ap.add_argument("--bant", type=int, default=70); ap.add_argument("--yama", type=int, default=22)
    a = ap.parse_args()
    d = Path(a.klasor)
    man = json.loads((d / "manifest.json").read_text())
    dek = Image.open(d / f"_{a.ad}_dekupe.png").convert("RGBA")
    for c in man["cikti"]:
        if c["tur"] != "statik": continue
        f = c["format"]; st = Image.open(d / c["dosya"]).convert("RGBA")
        Lk = katman(st, dek, c["urun_kutusu"], a.bant, a.yama)
        Lk.save(d / f"_{a.ad}_zincir_{f}.png")
        out = st.copy(); out.alpha_composite(Lk); out.convert("RGB").save(d / c["dosya"])
        v = d / f"{a.ad}_{f}.mp4"
        if v.exists():
            tmp = d / f"_{a.ad}_{f}_tmp.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(v), "-i", str(d / f"_{a.ad}_zincir_{f}.png"),
                            "-filter_complex", "[0:v][1:v]overlay=0:0:format=auto,setsar=1,format=yuv420p[v]", "-map", "[v]", "-map", "0:a?",
                            "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-colorspace", "bt709", "-color_primaries", "bt709",
                            "-color_trc", "bt709", "-c:a", "copy", "-movflags", "+faststart", str(tmp)], check=True)
            tmp.replace(v)
        print(a.ad, f, "tamam")


if __name__ == "__main__":
    main()
