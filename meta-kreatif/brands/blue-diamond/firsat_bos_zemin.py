"""Fırsat şablonu: yüzüksüz saten zemin (ürün değişimi için, kredisiz).
1) Referans yüzük maskesi: ISNet (rembg) + gölge payı  2) LaMa (ONNX) ile alan doldurma, yalnız maske içine harmanlama.
  python firsat_bos_zemin.py  ->  firsat/zemin_bos_{fmt}.png (+ 9:16 safe zone kaydırmalı _sz)"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort
from PIL import Image

HERE = Path(__file__).parent
LAMA = Path("/home/claude/models/lama_fp32.onnx")
OUT = HERE / "firsat"


def ring_mask(img):
    from rembg import new_session, remove
    sess = new_session("isnet-general-use")
    m = np.asarray(remove(img, session=sess, only_mask=True, post_process_mask=True)).astype(np.uint8)
    m = (m > 40).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    k = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))  # en büyük bileşen = yüzük
    m = (lab == k).astype(np.uint8)
    x, y, w, h = st[k, :4]
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8))
    # yüzük içi delik + V boşluğu dahil: dolu dış kontur
    cnts, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    full = np.zeros_like(m)
    cv2.drawContours(full, cnts, -1, 1, -1)
    full = cv2.dilate(full, np.ones((31, 31), np.uint8))
    # temas gölgesi: alt kenardan aşağı uzat
    sh = np.zeros_like(full)
    sh[y + int(h * 0.75):min(full.shape[0], y + h + int(h * 0.12)), max(0, x - 20):x + w + 20] = 1
    full |= cv2.dilate(sh & cv2.dilate(full, np.ones((1, 1), np.uint8), iterations=0) | sh * 0, np.ones((1, 1), np.uint8))
    full |= sh
    return full, (int(x), int(y), int(w), int(h))


def lama(img, mask, sess):
    ys, xs = np.where(mask)
    cx, cy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
    side = int(max(xs.max() - xs.min(), ys.max() - ys.min()) * 1.5)
    H, W = mask.shape
    side = min(side, W, H)
    x0 = int(np.clip(cx - side / 2, 0, W - side)); y0 = int(np.clip(cy - side / 2, 0, H - side))
    crop = np.asarray(img)[y0:y0 + side, x0:x0 + side]
    mc = mask[y0:y0 + side, x0:x0 + side]
    a = cv2.resize(crop, (512, 512), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    mm = (cv2.resize(mc.astype(np.float32), (512, 512), interpolation=cv2.INTER_LINEAR) > 0.01).astype(np.float32)
    out = sess.run(None, {"image": a.transpose(2, 0, 1)[None], "mask": mm[None, None]})[0][0].transpose(1, 2, 0)
    out = np.clip(out if out.max() > 2 else out * 255, 0, 255).astype(np.uint8)
    up = cv2.resize(out, (side, side), interpolation=cv2.INTER_CUBIC)
    # yalnız maske içi + yumuşak geçiş
    soft = cv2.GaussianBlur(cv2.dilate(mc, np.ones((9, 9), np.uint8)).astype(np.float32), (0, 0), 6)[..., None]
    res = np.asarray(img).copy()
    blk = res[y0:y0 + side, x0:x0 + side].astype(np.float32)
    res[y0:y0 + side, x0:x0 + side] = (blk * (1 - soft) + up.astype(np.float32) * soft).astype(np.uint8)
    # ince saten dokusu: 512'den büyütmenin yumuşaklığını referans gren ile telafi et
    return Image.fromarray(res)


def grain(img, mask, ref, strength=1.0):
    """Doldurulan alana referanstaki yüksek frekanslı gren (JPEG/saten dokusu) eklenir."""
    a = np.asarray(img).astype(np.float32)
    r = np.asarray(ref).astype(np.float32)
    hf = r - cv2.GaussianBlur(r, (0, 0), 2)
    keep = (1 - cv2.dilate(mask, np.ones((61, 61), np.uint8))).astype(bool)
    hfv = hf[keep]
    rng = np.random.default_rng(7)
    idx = rng.integers(0, len(hfv), size=mask.sum())
    a[mask.astype(bool)] += hfv[idx] * strength
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


if __name__ == "__main__":
    so = ort.SessionOptions(); so.enable_cpu_mem_arena = False
    sess = ort.InferenceSession(str(LAMA), so, providers=["CPUExecutionProvider"])
    meta = {}
    for fmt in ("1x1", "4x5", "9x16"):
        plate = Image.open(OUT / f"zemin_{fmt}.png").convert("RGB")
        m, bb = ring_mask(plate)
        Image.fromarray(m * 255).save(OUT / f"_yuzuk_maske_{fmt}.png")
        filled = lama(plate, m, sess)
        filled = grain(filled, cv2.erode(m, np.ones((15, 15), np.uint8)), plate, 0.9)
        filled.save(OUT / f"zemin_bos_{fmt}.png")
        meta[fmt] = {"yuzuk_bbox": bb}
        print(fmt, "yüzük bbox", bb)
        if fmt == "9x16":
            a = np.asarray(filled)
            Image.fromarray(np.concatenate([a[60:], a[-1:-61:-1]], 0)).save(OUT / "zemin_bos_9x16_sz.png")
    (OUT / "yuzuk.json").write_text(json.dumps(meta, indent=1))
