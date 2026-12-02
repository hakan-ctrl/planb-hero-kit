"""Zen 0,70 sahnesinde yüzük bandının altında kalan kahverengi/paslı leke (silinen kaidenin kalıntısı) temizlenir
(Sahip, 18 Eki 2026: "ürün görselinin alt kısmı problemli olmuş ... paslı gibi duruyor"; kredisiz).
Maske: band alt kenarının altındaki bölgede gümüş metal olmayan (C<8 ve L>35 değil) pikseller; LaMa ile doldurulur, gren eklenir.
  python alt_temizle.py  ->  urunler/3001692055/ai_sahne_v1_acik2/master.png"""
import sys
from pathlib import Path
import cv2, numpy as np
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "blue-diamond"))
import onnxruntime as ort
from firsat_bos_zemin import lama, grain, LAMA
Z = Path(__file__).resolve().parent.parent / "urunler" / "3001692055"
src = Z / "ai_sahne_v1_acik" / "master.png"; out = Z / "ai_sahne_v1_acik2"; out.mkdir(exist_ok=True)
img = Image.open(src).convert("RGB"); a = np.asarray(img)
lab = cv2.cvtColor(a, cv2.COLOR_RGB2LAB).astype(np.float32); L = lab[..., 0] * 100 / 255; C = np.hypot(lab[..., 1] - 128, lab[..., 2] - 128)
metal = ((C < 4) & (L > 35)).astype(np.uint8)
metal = cv2.morphologyEx(metal, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
bolge = np.zeros(L.shape, np.uint8); bolge[1995:2135, 640:1510] = 1
# leke yalnız her sütunda metalin en alt pikselinin altında aranır (iç bant, gravür ve taş korunur)
alt = np.zeros(L.shape, np.uint8)
mt = (C < 8) & (L > 35)
for x in range(640, 1510):
    ys = np.nonzero(mt[1900:2135, x])[0]
    y0 = 1900 + (ys.max() - 6 if len(ys) else 0)
    alt[max(y0, 1995):2135, x] = 1
# metalin hemen altındaki kahverengi: metal değil, çok koyu zemin değil ya da sıcak tonlu
leke = alt & (1 - cv2.dilate(metal, np.ones((3, 3), np.uint8))) & (((L > 4) & (lab[..., 1] - 128 > 3)) | (L > 12)).astype(np.uint8)
leke = cv2.dilate(leke, np.ones((9, 9), np.uint8)) & (1 - metal) & alt
so = ort.SessionOptions(); so.enable_cpu_mem_arena = False
sess = ort.InferenceSession(str(LAMA), so, providers=["CPUExecutionProvider"])
res = lama(img, leke.astype(np.uint8), sess)
res = grain(res, leke, img, 1.0)
# bandın alt kenarındaki metalde kalan sıcak (kahverengi) ton nötrlenir
r = np.asarray(res).copy(); lb = cv2.cvtColor(r, cv2.COLOR_RGB2LAB).astype(np.float32)
mk = (bolge & ((L > 25) & (C < 12)).astype(np.uint8)).astype(np.float32)
mk = cv2.GaussianBlur(mk, (0, 0), 2)
lb[..., 1] = 128 + (lb[..., 1] - 128) * (1 - 0.85 * mk); lb[..., 2] = 128 + (lb[..., 2] - 128) * (1 - 0.85 * mk)
res = Image.fromarray(cv2.cvtColor(np.clip(lb, 0, 255).astype(np.uint8), cv2.COLOR_LAB2RGB))
res.save(out / "master.png", compress_level=3)
(out / "master_url.txt").write_text((Z / "ai_sahne_v1_acik" / "master_url.txt").read_text().strip() + " (alt leke temizlendi)\n")
Image.fromarray((leke * 255).astype(np.uint8)).save(out / "_leke_maske.png")
print(out, int(leke.sum()))
