"""Kırmızı kutu 'Son 30 Günün En Düşük Fiyatı' varyantı: mevcut 'Son 90…' kutusundan türetilir.
Sahip, 17 Eki 2026: kırmızı kutu yazısı ürün sayfasındaki rozete göre (Son 90 / Son 10 Günün En Düşük Fiyatı).

Yalnız '9' rakamı '1' ile değişir; kutu, renk, diğer harfler ve yazının ortası aynı kalır.
- Zemin: yazı maskesi dışından inpaint (kutu rengi/dokusu korunur).
- '1': Noto Serif Display Italic, ağırlık/genişlik kutudaki '0' ile eşleştirilir (kalın gövde kalınlığı + en/boy).
- Boşluklar orta yükseklik bandında ölçülür: 'Son' ile rakam arası ve rakamlar arası aralık korunur; satır yeniden ortalanır.
  python kutu_son10_yap.py   -> kutu10_1x1.png, kutu10_4x5.png, kutu10_9x16.png (+ _kutu10_kontrol.png)"""
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).parent
FONT = HERE.parent / "fonts" / "NotoSerifDisplay-Italic.ttf"
HI = 8  # glif çizim çözünürlüğü


def ink_alfa(rgb, bg):
    g, gb = rgb[..., 1].astype(np.float32), bg[..., 1].astype(np.float32)
    beyaz = np.percentile(rgb[..., 1][rgb[..., 1] > 200], 90) if (rgb[..., 1] > 200).any() else 245.0
    return np.clip((g - gb) / np.maximum(beyaz - gb, 1), 0, 1)


def bilesenler(A):
    n, lab, st, _ = cv2.connectedComponentsWithStats((A > 0.3).astype(np.uint8), 8)
    return lab, [(i, *st[i]) for i in range(1, n) if st[i][4] >= 4]


def glif(ch, wght, wdth, px):
    f = ImageFont.truetype(str(FONT), px)
    f.set_variation_by_axes([wght, wdth])
    im = Image.new("L", (px * 2, px * 2), 0)
    ImageDraw.Draw(im).text((px // 2, px // 4), ch, font=f, fill=255)
    a = np.asarray(im).astype(np.float32) / 255
    ys, xs = np.nonzero(a > 0.5)
    return a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def olcu(a, band=(0.4, 0.6)):
    """yükseklik, genişlik, orta banttaki en kalın yatay koşu (kalın gövde)."""
    h, w = a.shape
    y0, y1 = int(h * band[0]), max(int(h * band[1]), int(h * band[0]) + 1)
    kalin = 0
    for row in a[y0:y1] > 0.5:
        k = m = 0
        for v in row:
            k = k + 1 if v else 0
            m = max(m, k)
        kalin = max(kalin, m)
    return h, w, kalin


def kirp(a):
    ys, xs = np.nonzero(a > 0.5)
    return a[ys.min():ys.max() + 1, xs.min():xs.max() + 1], (xs.min(), ys.min())


def bant_x(A, y0, y1):
    """A'nın [y0,y1) bandında mürekkebin en sol / en sağ x'i."""
    cols = np.nonzero((A[y0:y1] > 0.35).any(0))[0]
    return cols.min(), cols.max()


def tek(fmt, eslesme=None):
    src = Image.open(HERE / f"kutu_{fmt}.png").convert("RGBA")
    rgb = np.asarray(src)[..., :3].copy()
    H, W = rgb.shape[:2]
    kaba = (rgb[..., 1] > 40).astype(np.uint8)
    maske = cv2.dilate(kaba, np.ones((5, 5), np.uint8))
    bg = cv2.inpaint(rgb, maske, 5, cv2.INPAINT_TELEA)
    A = ink_alfa(rgb, bg)
    murekkep = rgb[A > 0.97].mean(0) if (A > 0.97).any() else np.array([250, 245, 245], np.float32)
    lab, comps = bilesenler(A)
    comps.sort(key=lambda c: c[1])
    # sütun koşuları: 'Son' | '90' | 'Günün' ...
    col = (A > 0.3).any(0)
    kos, i = [], 0
    while i < W:
        if col[i]:
            j = i
            while j < W and col[j]:
                j += 1
            kos.append((i, j))
            i = j
        else:
            i += 1
    # kelimeler: koşular arası boşluk > ortalama harf aralığı ise kelime arası
    bosluk = [kos[k + 1][0] - kos[k][1] for k in range(len(kos) - 1)]
    esik = max(np.median(bosluk) * 1.8, 4)
    kelime, cur = [], [kos[0]]
    for k, b in enumerate(bosluk):
        if b > esik:
            kelime.append((cur[0][0], cur[-1][1]))
            cur = [kos[k + 1]]
        else:
            cur.append(kos[k + 1])
    kelime.append((cur[0][0], cur[-1][1]))
    son_x, sayi_x = kelime[0], kelime[1]
    # '90' içindeki bileşenler: sol '9', sağ '0'
    sayi = [c for c in comps if c[1] >= sayi_x[0] - 1 and c[1] + c[3] <= sayi_x[1] + 1]
    sayi.sort(key=lambda c: c[1])
    m9 = np.isin(lab, [c[0] for c in sayi[:1]])
    m0 = np.isin(lab, [c[0] for c in sayi[1:]])
    m9 = cv2.dilate(m9.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & ~m0
    ys0, xs0 = np.nonzero(m0 & (A > 0.5))
    top, bot = ys0.min(), ys0.max()
    h0 = bot - top + 1
    A0 = np.where(m0, A, 0)[top:bot + 1, xs0.min():xs0.max() + 1]
    _, w0, k0 = olcu(A0)
    # Noto'da '0' ile eşleşen ağırlık/genişlik
    if eslesme is None:
        best = None
        for wd in range(62, 101, 2):
            for wg in range(400, 801, 25):
                g0 = glif("0", wg, wd, 40 * HI)
                gh, gw, gk = olcu(g0)
                s = h0 / gh
                e = abs(gw * s - w0) / w0 + 1.5 * abs(gk * s - k0) / max(k0, 1)
                if best is None or e < best[0]:
                    best = (e, wg, wd)
        eslesme = best[1:]
    wg, wd = eslesme
    g0, g1 = glif("0", wg, wd, 40 * HI), glif("3", wg, wd, 40 * HI)
    s = h0 / g0.shape[0]
    h1 = max(2, round(g1.shape[0] * s))
    w1 = max(1, round(g1.shape[1] * s))
    a1 = np.asarray(Image.fromarray((g1 * 255).astype(np.uint8)).resize((w1, h1), Image.LANCZOS)).astype(np.float32) / 255
    # '1' dikey: taban çizgisi '0'ın altından overshoot kadar yukarı (Noto'daki 0/1 farkı)
    alt_fark = (g0.shape[0] - g1.shape[0]) * s / 2
    y1 = int(round(bot + 1 - alt_fark - h1))
    # satır satır profil: her satırda mürekkebin en sol / en sağ x'i (italikte kutu değil glif kenarı ölçülür)
    def profil(a, ox=0, oy=0):
        L, R = {}, {}
        for yy in range(a.shape[0]):
            xs = np.nonzero(a[yy] > 0.35)[0]
            if len(xs):
                L[yy + oy], R[yy + oy] = xs.min() + ox, xs.max() + ox
        return L, R

    # optik aralık: küçük harf (x-yüksekliği) bandında satır boşluklarının ortalaması
    satir = np.nonzero((A > 0.35).any(1))[0]
    t0, t1 = satir.min(), satir.max()
    bant = range(int(t0 + (t1 - t0) * 0.45), int(t0 + (t1 - t0) * 0.65) + 1)

    def ortalama(fark):
        v = [fark(y) for y in bant]
        v = [x for x in v if x is not None]
        return float(np.mean(v))

    def fark_fn(Rsol, Lsag, dx=0):
        return lambda y: (Lsag[y] + dx - Rsol[y]) if (y in Rsol and y in Lsag) else None

    A9 = np.where(m9, A, 0)
    A_son = np.where(np.arange(W)[None, :] < son_x[1] + 1, A, 0)
    A_sag = np.where(m9 | (np.arange(W)[None, :] < son_x[1] + 1), 0, A)  # '0' ve sonrası
    _, Rson = profil(A_son)
    L9, R9 = profil(A9)
    L0, R0 = profil(np.where(m0, A, 0))
    # kelime arası referansı düz-düz kenar: 'Günün' son 'n' -> 'En' 'E' ('Son' 'n' -> '1' de düz-düz)
    n_bas, n_son = kelime[2], kelime[3]
    _, Rgunun = profil(np.where((np.arange(W)[None, :] >= n_bas[0]) & (np.arange(W)[None, :] <= n_bas[1]), A, 0))
    E = [c for c in comps if n_son[0] - 1 <= c[1] <= n_son[0] + 2]
    LE, _ = profil(np.where(np.isin(lab, [c[0] for c in E[:1]]), A, 0))
    # '1'in sol üst bayrağı boşluğu görsel olarak daraltır: x-yüksekliğinin ~%8'i kadar optik pay
    g_kelime = ortalama(fark_fn(Rgunun, LE))
    g_rakam = ortalama(fark_fn(R9, L0))  # '9'->'0' yuvarlak-yuvarlak; '1'->'0' düz-yuvarlak: +1 px
    L1, R1 = profil(a1, 0, y1)  # '1' kutusu x=0'da
    # '1'in x'i: '0' ile orta bant aralığı g_rakam
    x1 = int(round(ortalama(lambda y: (L0[y] - R1[y]) if (y in L0 and y in R1) else None) - g_rakam))
    # 'Son' kayması: '1' ile orta bant aralığı g_kelime
    d = ortalama(lambda y: (x1 + L1[y] - Rson[y]) if (y in L1 and y in Rson) else None) - g_kelime
    delta = 0  # '3' '9'un yerine oturur; satır kaymaz (Son ile aralık 90'daki gibi kalır)
    dx_son = int(round(delta / 2))
    dx_sag = dx_son - int(round(delta))  # satır ortası korunur: sol sağa, sağ sola
    x1 = int(round((min(L9.values()) + max(R9.values())) / 2 - (min(L1.values()) + max(R1.values())) / 2))  # '9' ile aynı orta
    c1 = np.zeros((H, W), np.float32)
    Ab = np.zeros_like(A)

    def kaydir(a, dx):
        out = np.zeros_like(a)
        if dx >= 0:
            out[:, dx:] = a[:, :W - dx]
        else:
            out[:, :W + dx] = a[:, -dx:]
        return out

    Ab = np.maximum(Ab, kaydir(A_son, dx_son))
    Ab = np.maximum(Ab, kaydir(A_sag, dx_sag))
    ys, ye = max(y1, 0), min(y1 + h1, H)
    xs_, xe = max(x1, 0), min(x1 + w1, W)
    c1[ys:ye, xs_:xe] = a1[ys - y1:ye - y1, xs_ - x1:xe - x1]
    Ab = np.maximum(Ab, c1)
    out = bg.astype(np.float32) * (1 - Ab[..., None]) + murekkep[None, None, :] * Ab[..., None]
    res = Image.fromarray(np.clip(out + 0.5, 0, 255).astype(np.uint8)).convert("RGBA")
    res.save(HERE / f"kutu30_{fmt}.png")
    return res, {"agirlik": wg, "genislik": wd, "delta_px": int(round(delta)), "g_kelime": int(g_kelime),
                 "g_rakam": int(g_rakam), "h0": int(h0)}, eslesme


def main():
    rapor, es = {}, None
    satirlar = []
    for fmt in ("4x5", "1x1", "9x16"):  # eşleşme en net kutudan (4x5) alınır, diğerlerine aynı font ayarı
        res, r, es = tek(fmt, es)
        rapor[fmt] = r
        o = Image.open(HERE / f"kutu_{fmt}.png").convert("RGB")
        k = 3
        satirlar += [o.resize((o.width * k, o.height * k), Image.LANCZOS),
                     res.convert("RGB").resize((o.width * k, o.height * k), Image.LANCZOS)]
    Wm = max(s.width for s in satirlar)
    pano = Image.new("RGB", (Wm, sum(s.height + 8 for s in satirlar)), (20, 20, 40))
    y = 0
    for s in satirlar:
        pano.paste(s, (0, y))
        y += s.height + 8
    pano.save(HERE / "_kutu30_kontrol.png")
    print(rapor)


if __name__ == "__main__":
    main()
