"""Zen Ekim 26 finallerinden metinsiz sahne plakası (önizleme, doğrulama ve AI stil referansı için; kredisiz).
Maske: finalin kendi beyaz metin pikselleri (üst blok), kırmızı rozet, fiyat alt çizgisi, logo kutusu.
Doldurma: LaMa (ONNX) — bölge bölge, yalnız maske içine harmanlanır, gren eklenir.
  1:1 <- z7, 9:16 <- z6, 4:5 <- 9:16 plakasından kırpım (metin bloğu 1:1'e göre +45 px olacak şekilde)
  python zemin_hazirla.py  ->  ../firsat/zemin_{1x1,4x5,9x16}.png + _maske_*.png"""
import sys
from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort
from PIL import Image

HERE = Path(__file__).resolve().parent
Z = HERE.parent
sys.path.insert(0, str(Z.parents[1] / "brands" / "blue-diamond"))
from firsat_bos_zemin import grain, lama  # noqa: E402

LAMA = Path("/home/claude/models/lama_fp32.onnx")


def maske(img: np.ndarray, dy: int, rozet_c) -> list[np.ndarray]:
    H, W, _ = img.shape
    mn = img.min(2).astype(np.int32)
    r, g, b = (img[..., i].astype(np.int32) for i in range(3))
    parcalar = []
    # üst metin bloğu (ct, ürün adı, slogan, fiyat satırı + alt çizgi)
    m = np.zeros((H, W), np.uint8)
    y0, y1 = 80 + dy, 372 + dy
    blok = (mn[y0:y1] > 95) | ((r[y0:y1] > 130) & (g[y0:y1] < 70) & (r[y0:y1] - g[y0:y1] > 90))
    m[y0:y1] = blok
    m[:, :150] = 0; m[:, 930:] = 0  # rozet ayrı
    m = cv2.dilate(m, np.ones((17, 17), np.uint8))  # harf kenarı + hafif gölge
    parcalar.append(m)
    # rozet (kırmızı + içindeki yazı): daire
    m = np.zeros((H, W), np.uint8)
    cv2.circle(m, rozet_c, 100, 1, -1)
    parcalar.append(m)
    return parcalar


def logo_maskesi(H, W, kutu):
    m = np.zeros((H, W), np.uint8)
    x, y, w, h = kutu
    m[y - 8:y + h + 8, x - 10:x + w + 10] = 1
    return m


def gren(img: Image.Image, mask: np.ndarray, kaynak: np.ndarray, guc=0.6) -> Image.Image:
    """Doldurulan alana temiz bölgeden (metinsiz saten) örneklenmiş ince gren."""
    a = np.asarray(img).astype(np.float32)
    hf = kaynak - cv2.GaussianBlur(kaynak, (0, 0), 2)
    hfv = hf.reshape(-1, 3)
    rng = np.random.default_rng(7)
    sel = mask.astype(bool)
    a[sel] += hfv[rng.integers(0, len(hfv), size=sel.sum())] * guc
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def doldur(img: Image.Image, parcalar, sess, temiz: np.ndarray) -> Image.Image:
    out = img
    for m in parcalar:
        # delik önce düz doldurulur: LaMa girdisinde eski harf izi kalmasın (aksi halde hayalet harf üretiyor)
        on = cv2.inpaint(np.ascontiguousarray(np.asarray(out)), m.astype(np.uint8), 5, cv2.INPAINT_TELEA)
        out = lama(Image.fromarray(on), m.astype(np.uint8), sess)
    hepsi = np.maximum.reduce(parcalar)
    return gren(out, cv2.erode(hepsi, np.ones((5, 5), np.uint8)), temiz)


def main():
    so = ort.SessionOptions(); so.enable_cpu_mem_arena = False
    sess = ort.InferenceSession(str(LAMA), so, providers=["CPUExecutionProvider"])
    R = Z / "referans" / "meta_ekim26"
    out = Z / "firsat"
    # 1:1 doğrudan; 9:16'da metin bloğu 1:1 düzeninin 168 px aşağısı: aynı geometride (1080x1080 dilim) doldurulur,
    # LaMa büyük kırpımda harf gölgesi bırakıyor
    for fmt, src, dy, logo, rc, temiz in (
            ("1x1", "z7.jpg", 0, (468, 934, 144, 84), (943, 520), (20, 380, 160, 700)),
            ("9x16", "z6.jpg", 168, (468, 1168, 144, 84), (913, 519), (20, 380, 160, 700))):
        im = Image.open(R / src).convert("RGB")
        a = np.asarray(im)
        dilim = Image.fromarray(a[dy:dy + 1080])
        da = np.asarray(dilim)
        p = maske(da, 0, rc)
        x0, y0, x1, y1 = temiz
        dolu = doldur(dilim, p, sess, da[y0:y1, x0:x1].astype(np.float32))
        b = a.copy()
        b[dy:dy + 1080] = np.asarray(dolu)
        lm = logo_maskesi(*a.shape[:2], logo)
        son = doldur(Image.fromarray(b), [lm], sess, da[y0:y1, x0:x1].astype(np.float32))
        tam = np.zeros(a.shape[:2], np.uint8)
        tam[dy:dy + 1080] = np.maximum.reduce(p)
        Image.fromarray((np.maximum(tam, lm) * 255).astype(np.uint8)).save(out / f"_maske_{fmt}.png")
        son.save(out / f"zemin_{fmt}.png")
        print(fmt)
    z916 = Image.open(out / "zemin_9x16.png")
    top = 168 - 45
    z916.crop((0, top, 1080, top + 1350)).save(out / "zemin_4x5.png")
    print("4x5 <- 9x16 kırpım y", top)


if __name__ == "__main__":
    main()
