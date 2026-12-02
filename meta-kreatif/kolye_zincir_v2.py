"""Kolye zinciri uzatma v2 (17 Kas 2026). Kural (Kasım seti): zincir kadrajın üst kenarına kadar uzanır,
yukarı doğru silikleşir (tepede %18), yazı satırlarında ek %35 kısılır, yazının ve rozetin altında kalır; bulanıklık yok.
v1'den farkı: uzatma, packshot'taki gerçek zincirin üst parçası zincir halka periyoduyla kopyalanarak
(çakışmasız döşeme) yapılır; böylece kesik, çift iz ve kalınlaşma olmaz.
  python kolye_zincir_v2.py <out_klasoru> <ad> [--bant 160]"""
import argparse, json, subprocess
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage


def kollar(al, bant):
    """dekupe alfasının üst bandındaki zincir kollarını bul: her kol için (maske, eğim k: dx/dy)."""
    H, W = al.shape
    ust = al[:bant] > 0.25
    lab, n = ndimage.label(ndimage.binary_dilation(ust, iterations=3))
    out = []
    for i in range(1, n + 1):
        m = (lab == i) & ust
        if m.sum() < 40: continue
        ys, xs = np.nonzero(m)
        t0 = int(ys.min())
        kenar = xs.min() <= 3 or xs.max() >= W - 4
        if t0 > 6 and not kenar: continue  # kadraj kenarına değmeyen parça zincir ucu değil
        sat = []
        for y in range(t0, bant):
            r = np.nonzero(m[y])[0]
            if len(r): sat.append((y, r.mean()))
        s = np.array(sat)
        k, c = np.polyfit(s[:, 0], s[:, 1], 1)
        out.append((lab == i, k, c, t0))
    return out


def periyot(prof, lo=18, hi=90):
    p = prof - prof.mean()
    best, L = -1, 40
    for lag in range(lo, min(hi, len(p) // 2)):
        c = np.dot(p[:-lag], p[lag:]) / (np.linalg.norm(p[:-lag]) * np.linalg.norm(p[lag:]) + 1e-6)
        if c > best: best, L = c, lag
    return L


def katman(st, U, kutu, bant, metin_maske, rozet_kutu):
    """kanvas boyutunda RGBA zincir uzatma katmanı."""
    Wc, Hc = st.size
    x0, y0, w, h = kutu
    A = U[..., 3] / 255.0
    lay = np.zeros((Hc, Wc, 4), np.float32)
    for m, k, c, t0 in kollar(A, bant):
        # periyot: kolun eksenine göre alfa profili
        ys = np.arange(t0, bant)
        prof = np.array([A[y, max(0, int(k * y + c) - 8):int(k * y + c) + 9].sum() for y in ys])
        L = periyot(prof)
        L = L * max(1, round(60 / L))      # ~60 px'lik döşeme (tam periyot katı)
        # yama: kolun en üst L satırı, o kola ait pikseller
        yama = U[t0:t0 + L].astype(np.float32).copy()
        yama[..., 3] *= m[t0:t0 + L]
        i = 1
        while True:
            dy = -i * L
            top = y0 + t0 + dy
            dx = k * dy
            if top + L < 0 or x0 + dx + w < 0 or x0 + dx > Wc: break
            ix = int(round(x0 + dx)); fx = x0 + dx - ix
            # alt piksel kaydırma: iki komşu kolonda doğrusal karışım (bulanıklık yaratmaz, 1 px altı)
            for sx, wgt in ((ix, 1 - fx), (ix + 1, fx)):
                if wgt <= 0: continue
                ya0, ya1 = max(0, top), min(Hc, top + L)
                xa0, xa1 = max(0, sx), min(Wc, sx + w)
                if ya0 >= ya1 or xa0 >= xa1: continue
                p = yama[ya0 - top:ya1 - top, xa0 - sx:xa1 - sx]
                a = p[..., 3:4] / 255 * wgt
                reg = lay[ya0:ya1, xa0:xa1]
                la = reg[..., 3:4] / 255
                oa = a + la * (1 - a)
                reg[..., :3] = np.where(oa > 0, (p[..., :3] * a + reg[..., :3] * la * (1 - a)) / np.maximum(oa, 1e-6), 0)
                reg[..., 3:4] = oa * 255
            i += 1
    # silikleşme: kutu tepesinde 1, kadraj tepesinde 0,18
    yy = np.arange(Hc, dtype=np.float32)[:, None]
    f = np.clip(0.18 + 0.82 * yy / max(1, y0), 0.18, 1.0)
    lay[..., 3] *= f
    # yazı satırları: ek %35 kısma; yazı pikselleri ve rozet üstte
    satir = metin_maske.any(1)
    satir = ndimage.binary_dilation(satir, iterations=6)
    lay[satir, 3] *= 0.65
    lay[..., 3] *= (1 - ndimage.binary_dilation(metin_maske, iterations=1))
    if rozet_kutu is not None:
        bx, by, bw, bh = rozet_kutu
        lay[by:by + bh, bx:bx + bw, 3] *= (1 - rozet_alfa(bw, bh))
    lay[y0:y0 + h, x0:x0 + w, 3] = 0        # kutu içi packshot'ın kendi zinciri
    return Image.fromarray(np.clip(lay, 0, 255).astype(np.uint8), "RGBA")


_ROZET = None
def rozet_alfa(bw, bh):
    r = _ROZET.resize((bw, bh), Image.LANCZOS)
    a = np.asarray(r)[..., 3] / 255.0
    return ndimage.binary_dilation(a > 0.05, iterations=6).astype(np.float32)


def main():
    global _ROZET
    ap = argparse.ArgumentParser()
    ap.add_argument("klasor"); ap.add_argument("ad")
    ap.add_argument("--bant", type=int, default=160)
    ap.add_argument("--sablon", required=True)
    a = ap.parse_args()
    d = Path(a.klasor)
    sab = json.loads(Path(a.sablon).read_text())
    kok = Path(a.sablon).parent
    _ROZET = Image.open(kok / sab["assets"]["bf_badge"]).convert("RGBA")
    man = json.loads((d / "manifest.json").read_text())
    dek = Image.open(d / f"_{a.ad}_dekupe.png").convert("RGBA")
    for c in man["cikti"]:
        if c["tur"] != "statik": continue
        f = c["format"]; st = Image.open(d / c["dosya"]).convert("RGB")
        x0, y0, w, h = c["urun_kutusu"]
        U = np.asarray(dek.resize((w, h), Image.LANCZOS)).astype(np.float32)
        S = np.asarray(st).astype(np.float32)
        lum = S @ np.array([.299, .587, .114])
        metin = (lum < 95)                  # #323232 yazı ve logo; zemin altın ~200+
        metin[y0:] = False
        rk = [s["box"] for s in sab["formats"][f]["slots"] if s.get("field") == "bf_badge"]
        Lk = katman(st, U, c["urun_kutusu"], min(a.bant, h // 3), metin, rk[0] if rk else None)
        Lk.save(d / f"_{a.ad}_zincir_{f}.png")
        out = st.convert("RGBA"); out.alpha_composite(Lk); out.convert("RGB").save(d / c["dosya"])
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
