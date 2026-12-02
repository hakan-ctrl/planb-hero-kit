"""9:16 fırsat zemini: referanstaki düz lacivert alt bölge (y>~1550) yerine saten dokusu alta kadar devam eder (kredisiz).

1) Yazı, kırmızı kutu, rozet ve logo alanları LaMa ile temizlenir (TELEA lekesi kalmaz; aşağıdaki uzatma bu bölgeyi kaynak alır).
2) Yüzüksüz sürüm: yüzük maskesi LaMa ile doldurulur.
3) Uzatma: alt saten şeridi (y 1000-1560) 180° döndürülüp dikişte bant yönü en iyi oturacak yatay kaymayla alta eklenir,
   1460-1600 arası yumuşak geçiş, en altta hafif kararma. Zemin 1980 px olur (safe zone için 60 px yukarı kaydırma payı).
Çıktı: firsat/zemin_9x16(_bos)_uzun.png (1980) ve şablonun kullandığı firsat/zemin_9x16(_bos)_sz.png (1920, kaydırılmış).
  python firsat_alt_uzat.py"""
import json
import shutil
import sys
from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort
from PIL import Image

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from firsat_bos_zemin import LAMA, lama  # noqa: E402

OUT = HERE / "firsat"
REF = HERE / "referans" / "firsat"
FMT, U, B0, B1 = "9x16", 1980, 1460, 1600


def yazi_maskesi(a, o, R):
    """Yazı, fiyat, kutu, logo: tam dikdörtgen (kenar yumuşatma pikselleri kalmasın, LaMa iz bırakmasın); rozet: daire."""
    mask = np.zeros(a.shape[:2], np.uint8)
    pad = {"head_light": 16, "head_bold": 16, "old": 14, "cur": 14, "logo": 14, "strike": 8, "redbox": 8}
    for k, p in pad.items():
        X0, Y0, X1, Y1 = o[k]
        mask[Y0 - p:Y1 + p + 1, X0 - p:X1 + p + 1] = 1
    cx, cy, _ = o["badge_inner"]
    yy, xx = np.mgrid[0:mask.shape[0], 0:mask.shape[1]]
    mask[np.hypot(xx - cx, yy - cy) <= R + 6] = 1
    return mask


def gren(img, mask, kaynak_mask, band=(1000, 1560)):
    """Doldurulan alana, maske dışındaki dokulu satenden yüksek frekanslı gren eklenir."""
    a = np.asarray(img).astype(np.float32)
    hf = a - cv2.GaussianBlur(a, (0, 0), 2)
    ok = np.zeros(mask.shape, bool)
    ok[band[0]:band[1]] = True
    ok &= ~cv2.dilate(kaynak_mask, np.ones((31, 31), np.uint8)).astype(bool)
    pool = hf[ok]
    m = cv2.erode(mask, np.ones((7, 7), np.uint8)).astype(bool)
    idx = np.random.default_rng(11).integers(0, len(pool), size=int(m.sum()))
    a[m] += pool[idx] * 0.9
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def lama_bilesen(img, mask, sess):
    """Birbirine yakın maske parçaları gruplanıp her grup ayrı LaMa geçişiyle doldurulur (yüksek çözünürlük korunur)."""
    n, lab = cv2.connectedComponents(cv2.dilate(mask, np.ones((61, 61), np.uint8)))
    for k in range(1, n):
        m = (mask & (lab == k).astype(np.uint8))
        if m.any():
            img = lama(img, m, sess)
    return img


def uzat(a, dx=None, sy0=None):
    """a: 1920 px temiz zemin (float). Döndürülmüş saten şeridi ile 1980 px'e uzatır."""
    H, W = a.shape[:2]

    def blok(s0, d):
        rot = a[s0:1560][::-1, ::-1]
        pad = np.pad(rot, ((0, 0), (400, 400), (0, 0)), mode="reflect")
        rot = pad[:, 400 - d:400 - d + W]
        n = U - B0
        return np.concatenate([rot] * int(np.ceil(n / len(rot))))[:n]

    if dx is None:
        best = None
        for s0 in (1000, 1060, 1120):
            for d in range(-360, 361, 20):
                t = blok(s0, d)
                e = np.abs(cv2.GaussianBlur(t[:80], (0, 0), 6) - cv2.GaussianBlur(a[B0:B0 + 80], (0, 0), 6)).mean()
                if best is None or e < best[0]:
                    best = (e, s0, d)
        _, sy0, dx = best
    base = np.zeros((U, W, 3), np.float32)
    base[:H] = a
    base[H:] = a[-1]
    top = np.zeros_like(base)
    top[B0:] = blok(sy0, dx)
    out = base.copy()
    for y in range(B0, U):
        w = 1.0 if y >= B1 else (y - B0) / (B1 - B0)
        w = w * w * (3 - 2 * w)
        out[y] = base[y] * (1 - w) + top[y] * w
    for y in range(1720, U):
        out[y] *= 1 - 0.30 * ((y - 1720) / (U - 1720)) ** 1.5
    return np.clip(out, 0, 255).astype(np.uint8), dx, sy0


if __name__ == "__main__":
    so = ort.SessionOptions(); so.enable_cpu_mem_arena = False
    sess = ort.InferenceSession(str(LAMA), so, providers=["CPUExecutionProvider"])
    o = json.loads((REF / "olcum.json").read_text())[FMT]
    R = json.loads((OUT / "varlik.json").read_text())[FMT]["rozet_r"]
    ref = Image.open(REF / f"firsat_{FMT}.jpg").convert("RGB")
    a = np.asarray(ref).astype(np.float32)
    m_yazi = yazi_maskesi(a, o, R)
    temiz = gren(lama_bilesen(ref, m_yazi, sess), m_yazi, m_yazi)
    m_yuzuk = (np.asarray(Image.open(OUT / f"_yuzuk_maske_{FMT}.png").convert("L")) > 127).astype(np.uint8)
    bos = gren(lama(temiz, m_yuzuk, sess), m_yuzuk, m_yazi | m_yuzuk)
    # aynı uzatma parametreleri her iki sürümde (yüzük kaynak şeridin üstünde kalır)
    bos_u, dx, sy0 = uzat(np.asarray(bos).astype(np.float32))
    temiz_u, _, _ = uzat(np.asarray(temiz).astype(np.float32), dx, sy0)
    for name in ("zemin_9x16.png", "zemin_bos_9x16.png", "zemin_9x16_sz.png", "zemin_bos_9x16_sz.png"):
        p = OUT / name
        if p.exists() and not (OUT / ("_eski_" + name)).exists():
            shutil.copy(p, OUT / ("_eski_" + name))
    temiz.save(OUT / "zemin_9x16.png")
    bos.save(OUT / "zemin_bos_9x16.png")
    Image.fromarray(temiz_u).save(OUT / "zemin_9x16_uzun.png")
    Image.fromarray(bos_u).save(OUT / "zemin_bos_9x16_uzun.png")
    Image.fromarray(temiz_u[60:]).save(OUT / "zemin_9x16_sz.png")
    Image.fromarray(bos_u[60:]).save(OUT / "zemin_bos_9x16_sz.png")
    print("uzatma: kaynak y", sy0, "-1560, yatay kayma", dx)
