"""Zen pilot sahnesinden kaideyi (kahverengi stand) siler (Sahip, 17 Eki 2026: "alttaki kahverengi standı kaldır,
onu istemiyoruz"; kredisiz).
Kaide maskesi: yüzüğün altındaki mat sıcak bölge (LAB b* > 8, L > 8; saten neredeyse siyah, b* ≈ 2,5).
Doldurma: yarım çözünürlükte Telea ön doldurma + LaMa, 4k'ya büyütme, satenden gren. Yüzük pikselleri korunur.
  python kaidesiz.py --surum v1  ->  urunler/3001692055/ai_sahne_<v>_kaidesiz/master.png"""
import argparse
import sys
from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort
from PIL import Image

HERE = Path(__file__).resolve().parent
Z = HERE.parent
sys.path.insert(0, str(Z.parent / "blue-diamond"))
from firsat_bos_zemin import grain, lama  # noqa: E402

LAMA = Path("/home/claude/models/lama_fp32.onnx")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--surum", default="v1")
    a = ap.parse_args()
    src = Z / "urunler" / "3001692055" / f"ai_sahne_{a.surum}"
    out = Z / "urunler" / "3001692055" / f"ai_sahne_{a.surum}_kaidesiz"
    out.mkdir(exist_ok=True)
    img = Image.open(src / "master.png").convert("RGB")
    W, H = img.size
    rgb = np.asarray(img)
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).astype(np.float32)
    L = cv2.GaussianBlur(lab[..., 0] * 100 / 255, (0, 0), 4)
    B = cv2.GaussianBlur(lab[..., 2] - 128, (0, 0), 4)
    # yüzük: ISNet maskesinin nötr renkli kısmı (kaide çıkarılmış), korunur
    m = np.asarray(Image.open(src / "sahne" / "_alfa.png").convert("L")) > 128
    yuzuk = m & (B <= 8)
    n, lb, st, _ = cv2.connectedComponentsWithStats(yuzuk.astype(np.uint8))
    k = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
    yuzuk = lb == k
    yb = int(np.nonzero(yuzuk.any(1))[0].max())
    sicak = ((B > 8) & (L > 8)).astype(np.uint8)
    sicak[: int(np.nonzero(yuzuk.any(1))[0].min())] = 0  # yüzüğün üstünde kaide yok
    sicak = cv2.morphologyEx(sicak, cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))
    n, lb, st, _ = cv2.connectedComponentsWithStats(sicak)
    kaide = np.zeros((H, W), np.uint8)
    for i in range(1, n):
        if st[i, cv2.CC_STAT_AREA] > W * H * 0.005:
            kaide |= (lb == i).astype(np.uint8)
    # kenar ışıması ve gölge payı; yüzük pikselleri maskeden çıkar (yüzük kaidenin üstünde duruyordu)
    kaide = cv2.dilate(kaide, np.ones((41, 41), np.uint8))
    # kenardaki sıcak hale (kaidenin yüzüğe vuran ışığı) yüzük sayılmaz: koruma yüzüğün 2 px içinden
    koru = cv2.erode(yuzuk.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    kaide[koru] = 0
    k2 = 2
    kucuk = img.resize((W // k2, H // k2), Image.LANCZOS)
    mk = cv2.resize(kaide, (W // k2, H // k2), interpolation=cv2.INTER_NEAREST)
    on = cv2.inpaint(np.ascontiguousarray(np.asarray(kucuk)), mk, 7, cv2.INPAINT_TELEA)
    dol = np.asarray(lama(Image.fromarray(on), mk, sess())).astype(np.float32)
    up = cv2.resize(dol, (W, H), interpolation=cv2.INTER_CUBIC)
    soft = cv2.GaussianBlur(kaide.astype(np.float32), (0, 0), 10)
    soft[koru] = 0
    soft = soft[..., None]
    res = Image.fromarray(np.clip(rgb * (1 - soft) + up * soft, 0, 255).astype(np.uint8))
    res = grain(res, cv2.erode(kaide, np.ones((21, 21), np.uint8)), img, 0.8)
    # kaidenin bandın alt yüzüne vurduğu bej ışık: yüzüğün alt yarısında sıcak renk nötrlenir (metal gümüş kalır)
    ys = np.nonzero(yuzuk.any(1))[0]
    alt = np.zeros((H, W), np.float32)
    alt[(ys.min() + ys.max()) // 2:] = 1
    w = cv2.GaussianBlur((cv2.dilate(yuzuk.astype(np.uint8), np.ones((9, 9), np.uint8)) * alt), (0, 0), 3)
    rl = cv2.cvtColor(np.asarray(res), cv2.COLOR_RGB2LAB).astype(np.float32)
    Bc, Ac = rl[..., 2] - 128, rl[..., 1] - 128
    g = w * np.clip(Bc / 6.0, 0, 1)  # yalnız sıcak (b* > 0) yönde
    rl[..., 2] = 128 + Bc * (1 - 0.8 * g)
    rl[..., 1] = 128 + Ac * (1 - 0.6 * g)
    res = Image.fromarray(cv2.cvtColor(np.clip(rl, 0, 255).astype(np.uint8), cv2.COLOR_LAB2RGB))
    res.save(out / "master.png", compress_level=3)
    Image.fromarray(kaide * 255).save(out / "_kaide_maske.png")
    (out / "master_url.txt").write_text((src / "master_url.txt").read_text() + " (kaide yerelde silindi)\n")
    print(out, "yüzük altı y", yb)


def sess():
    so = ort.SessionOptions(); so.enable_cpu_mem_arena = False
    return ort.InferenceSession(str(LAMA), so, providers=["CPUExecutionProvider"])


if __name__ == "__main__":
    main()
