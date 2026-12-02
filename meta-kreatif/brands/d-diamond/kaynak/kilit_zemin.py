"""DD kilit sahnesi (Sahip, 17 Eki 2026: "0,50 karat için yaptığın süper olmuş onu kilitle, arkaplanı diğer 1 karat
pırlanta topaz yüzük arkaplanı yap sadece"; "o açıyı kullanma").
1) Zemin: topaz pilotunun (v2) AI master'ından yüzük + yansıması LaMa ile silinir (kredisiz)  -> firsat/zemin_ai_master.png
2) Sahne: Ekim 26 ajans finalindeki 0,50 yüzük (3/4 açı, 4:5 plakadan ISNet dekupe) bu zemine yerleşir; yumuşak temas
   gölgesi + parlak yüzeyde hafif yansıma  -> urunler/2800091319/ai_sahne/master.png (9:16 4k, AI master biçiminde)
Yüzük, 4:5 plakadaki boyunun 2 katıyla yerleşir: ai_sahne_hazirla ~0,5 ölçekle küçültünce ajanstaki boyuna döner.
  python kilit_zemin.py"""
import sys
from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort
from PIL import Image, ImageFilter

HERE = Path(__file__).resolve().parent
D = HERE.parent
sys.path.insert(0, str(D.parent / "blue-diamond"))
from firsat_bos_zemin import grain, lama  # noqa: E402

LAMA = Path("/home/claude/models/lama_fp32.onnx")
PILOT = D / "urunler" / "2800011834" / "ai_sahne_v2"
HEDEF = D / "urunler" / "2800091319" / "ai_sahne"
OLCEK = 2.0          # 4:5 plaka -> master
TABAN_Y = 1766       # pilot yüzüğünün temas çizgisi (ışık ve yüzey ona göre)
CX = 1080
YANSIMA = 0.22       # parlak yüzeyde yansıma şiddeti (temas noktasında)
GOLGE = (110, 90, 40)


def en_buyuk(m: np.ndarray) -> np.ndarray:
    n, lab, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8))
    k = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
    return lab == k


def zemin_temizle(sess) -> Image.Image:
    master = Image.open(PILOT / "master.png").convert("RGB")
    W, H = master.size
    m = en_buyuk(np.asarray(Image.open(PILOT / "sahne" / "_alfa.png").convert("L")) > 40).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((41, 41), np.uint8))
    cnts, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    dolu = np.zeros_like(m)
    cv2.drawContours(dolu, cnts, -1, 1, -1)
    ys, xs = np.nonzero(dolu)
    y0, y1 = ys.min(), ys.max()
    # yansıma: temas çizgisinde aynalanmış siluet (+ bulanıklık payı)
    ayna = np.zeros_like(dolu)
    h = y1 - y0 + 1
    n = min(h, H - y1 - 1)
    ayna[y1 + 1:y1 + 1 + n] = dolu[y0:y1 + 1][::-1][:n]
    # pilotta yüzük 3/4 yatık: yansıması dik ayna değil, sol-alta kayık bir halka. Yansıma halkasını kapsayan elips
    # (pilot v2 master ölçümü: x 580-1540, y 1600-2580) eklenir
    elips = np.zeros_like(dolu)
    cv2.ellipse(elips, (1060, 2090), (500, 515), 0, 0, 360, 1, -1)
    maske = cv2.dilate(np.maximum.reduce([dolu, ayna, elips]), np.ones((61, 61), np.uint8))
    # yarım çözünürlükte doldur (LaMa 512 girdisinde daha az büyütme), sonra 4k'ya
    k = 2
    kucuk = master.resize((W // k, H // k), Image.LANCZOS)
    mk = cv2.resize(maske, (W // k, H // k), interpolation=cv2.INTER_NEAREST)
    on = cv2.inpaint(np.ascontiguousarray(np.asarray(kucuk)), mk, 7, cv2.INPAINT_TELEA)
    dol = np.asarray(lama(Image.fromarray(on), mk, sess)).astype(np.float32)
    up = cv2.resize(dol, (W, H), interpolation=cv2.INTER_CUBIC)
    soft = cv2.GaussianBlur(maske.astype(np.float32), (0, 0), 12)[..., None]
    a = np.asarray(master).astype(np.float32)
    out = Image.fromarray(np.clip(a * (1 - soft) + up * soft, 0, 255).astype(np.uint8))
    out = grain(out, cv2.erode(maske, np.ones((25, 25), np.uint8)), master, 0.8)
    Image.fromarray(maske * 255).save(D / "firsat" / "_zemin_ai_maske.png")
    return out


def yuzuk() -> Image.Image:
    plaka = Image.open(D / "firsat" / "zemin_4x5.png").convert("RGB")
    from rembg import new_session, remove
    m = np.asarray(remove(plaka, session=new_session("isnet-general-use"), only_mask=True, post_process_mask=True))
    b = en_buyuk(m > 128)
    ys, xs = np.nonzero(b)
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    a = np.where(b, m, 0).astype(np.uint8)
    cut = plaka.convert("RGBA")
    cut.putalpha(Image.fromarray(a))
    return cut.crop((x0, y0, x1 + 1, y1 + 1))


def sahne(zemin: Image.Image, cut: Image.Image) -> Image.Image:
    W, H = zemin.size
    cw, ch = round(cut.width * OLCEK), round(cut.height * OLCEK)
    r = cut.resize((cw, ch), Image.LANCZOS)
    px, py = CX - cw // 2, TABAN_Y - ch
    can = zemin.convert("RGBA")
    # temas gölgesi: bandın yere değdiği yer (alfanın en alt satırları)
    al = np.asarray(r.getchannel("A")) > 128
    alt = np.nonzero(al[int(ch * 0.9):].any(0))[0]
    gx0, gx1 = px + alt.min(), px + alt.max()
    sh = np.zeros((H, W), np.uint8)
    cv2.ellipse(sh, (int((gx0 + gx1) / 2), TABAN_Y - 6), (int((gx1 - gx0) * 0.62), int(cw * 0.045)), 0, 0, 360, 115, -1)
    shi = Image.fromarray(sh).filter(ImageFilter.GaussianBlur(cw * 0.04))
    g = Image.new("RGBA", (W, H), (*GOLGE, 255))
    g.putalpha(shi)
    can.alpha_composite(g)
    # yansıma: dikey ayna, temastan uzaklaştıkça söner ve bulanıklaşır
    ref = r.transpose(Image.FLIP_TOP_BOTTOM)
    ra = np.asarray(ref).astype(np.float32)
    fade = np.clip(1 - np.arange(ch) / (ch * 0.55), 0, 1) ** 1.6 * YANSIMA
    ra[..., 3] *= fade[:, None]
    ref = Image.fromarray(ra.astype(np.uint8), "RGBA").filter(ImageFilter.GaussianBlur(5))
    can.alpha_composite(ref, (px, TABAN_Y - 2))
    can.alpha_composite(r, (px, py))
    return can.convert("RGB")


def main():
    so = ort.SessionOptions(); so.enable_cpu_mem_arena = False
    sess = ort.InferenceSession(str(LAMA), so, providers=["CPUExecutionProvider"])
    z = zemin_temizle(sess)
    z.save(D / "firsat" / "zemin_ai_master.png", compress_level=3)
    print("zemin", z.size)
    cut = yuzuk()
    cut.save(D / "firsat" / "yuzuk050_dekupe.png")
    HEDEF.mkdir(parents=True, exist_ok=True)
    s = sahne(z, cut)
    s.save(HEDEF / "master.png", compress_level=3)
    print("master", s.size, "yüzük", cut.size, "->", round(cut.width * OLCEK), round(cut.height * OLCEK))


if __name__ == "__main__":
    main()
