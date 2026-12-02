"""Kolye packshot'ı için temiz kesim + kaynak çözünürlükte zincir uzatma (17 Kas 2026).
Beyaz zeminli packshot'ta:
  - uç (pendant): opak; bulunması: beyaz olmayan alan, açma ile ince zincir atılır, en büyük parça (--doldur: iç boşluklar
    da doldurulur; şeffaf taşlı uçlar için, ör. topaz).
  - zincir: beyazdan ayrıştırma (unmix) ile alfa + renk; halka araları şeffaf kalır, beyaz hale olmaz.
  - zincir kolları, packshot kenarından çıktıkları yerde gerçek zincir parçası halka periyoduyla kopyalanarak
    kaynak çözünürlükte uzatılır (ölçeklenmeden önce: halkalar net, ek yeri görünmez).
Çıktı: <cikti>/kesim.png (yalnız ürün, bbox kırpılmış; is_isle --gorsel), <cikti>/uzatma.png (genişletilmiş tuval,
yalnız uzatma), <cikti>/uzatma.json (kesimin genişletilmiş tuvaldeki yeri).
  python kolye_kes.py <packshot> <cikti_klasoru> [--doldur] [--acma 5]"""
import argparse, json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

PAD_UST, PAD_YAN = 2600, 1600


def unmix(C, a_min=0.0):
    lum_min = C.min(2)
    a = np.clip((252 - lum_min) / 75.0, 0, 1)
    a[a < 0.04] = 0
    rgb = np.where(a[..., None] > 0, (C - (1 - a[..., None]) * 255) / np.maximum(a[..., None], 1e-3), 255)
    return np.clip(rgb, 0, 255), a


def kollar(A, uc):
    """kenara (üst/yan) değen zincir kolları: [(maske, kenar noktası p0 (y,x), içe doğru birim yön u)]"""
    H, W = A.shape
    z = (A > 0.2) & ~ndimage.binary_dilation(uc, iterations=4)
    lab, n = ndimage.label(ndimage.binary_dilation(z, iterations=2))
    out = []
    tum = np.zeros_like(z)
    for i in range(1, n + 1):
        m = (lab == i) & z
        if m.sum() >= 150: tum |= m
    ys, xs = np.nonzero(tum)
    # kenar temasları: üst satırlar, sol ve sağ sütunlar ayrı ayrı 1B etiketlenir
    temas = []
    for kenar in ("ust", "sol", "sag"):
        if kenar == "ust": sel = ys <= 6; ek = xs
        elif kenar == "sol": sel = xs <= 6; ek = ys
        else: sel = xs >= W - 7; ek = ys
        if not sel.any(): continue
        v = np.sort(np.unique(ek[sel]))
        grup = np.split(v, np.nonzero(np.diff(v) > 40)[0] + 1)
        for g in grup:
            if len(g) < 2: continue
            gm = sel & (ek >= g.min()) & (ek <= g.max())
            temas.append(np.array([ys[gm].mean(), xs[gm].mean()]))
    if not temas: return out
    T = np.array(temas)
    dist = np.hypot(ys[:, None] - T[None, :, 0], xs[:, None] - T[None, :, 1])
    en = dist.argmin(1)
    for j, p0 in enumerate(T):
        sec = (en == j) & (dist[:, j] < 300)
        if sec.sum() < 60: continue
        P = np.stack([ys[sec], xs[sec]], 1).astype(float)
        c = P.mean(0)
        _, _, vt = np.linalg.svd(P - c, full_matrices=False)
        u = vt[0]
        if np.dot(c - p0, u) < 0: u = -u
        m = np.zeros_like(z); m[ys[en == j], xs[en == j]] = True
        out.append((m, p0, u))
    return out


def periyot(A, m, p0, u):
    ys, xs = np.nonzero(m)
    t = (ys - p0[0]) * u[0] + (xs - p0[1]) * u[1]
    sel = (t >= 0) & (t < 400)
    prof = np.bincount(t[sel].astype(int), weights=A[ys[sel], xs[sel]], minlength=400)[:400]
    p = prof - prof.mean()
    best, L = -1, 40
    for lag in range(14, 150):
        a, b = p[:-lag], p[lag:]
        c = np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-6)
        if c > best: best, L = c, lag
    return L * max(1, round(110 / L))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("packshot"); ap.add_argument("cikti")
    ap.add_argument("--doldur", action="store_true")
    ap.add_argument("--acma", type=int, default=5)
    ap.add_argument("--ust-kirp", type=int, default=0, help="packshot üstünden kırpılacak px (zincir buradan uzatılır, ürün büyür)")
    a = ap.parse_args()
    out = Path(a.cikti); out.mkdir(parents=True, exist_ok=True)
    im = Image.open(a.packshot)
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA"); bg = Image.new("RGB", im.size, "white"); bg.paste(im, mask=im.split()[-1]); im = bg
    C = np.asarray(im.convert("RGB")).astype(np.float32)[a.ust_kirp:]
    H, W = C.shape[:2]
    rgb, A = unmix(C)
    # uç
    from rembg import new_session, remove
    rm = remove(Image.fromarray(C.astype(np.uint8)), session=new_session("isnet-general-use"), post_process_mask=False)
    dolu = np.asarray(rm.getchannel("A")) > 128      # model maskesi: yansıma/gölge dışarıda, iç boşluklar korunur
    acik = ndimage.binary_opening(dolu, structure=np.ones((2 * a.acma + 1,) * 2))
    lab, n = ndimage.label(acik)
    if n == 0: raise SystemExit("uç bulunamadı")
    big = np.argmax(ndimage.sum(acik, lab, range(1, n + 1))) + 1
    uc = lab == big
    uc = ndimage.binary_dilation(uc, iterations=a.acma)  # açmada kaybolan kenarı geri al
    uc &= ndimage.binary_dilation(dolu, iterations=1)
    # modelin kaçırdığı uç parçaları (ör. alt tırnak/taş): uca bağlı beyaz-olmayan pikseller, uca yakın bölgede.
    # yansıma uçtan tam beyaz bir satırla ayrıldığı için bağlanmaz.
    renkli = C.min(2) < 238
    geri = ndimage.binary_propagation(uc & renkli, mask=renkli)
    ekle = geri & ndimage.binary_dilation(uc, iterations=90)
    ekle[:int(np.nonzero(uc)[0].mean())] = False      # yalnız ucun alt yarısı (üstte zincir/askı halkası var)
    uc |= ekle
    if a.doldur: uc = ndimage.binary_fill_holes(uc)
    ucy = ndimage.gaussian_filter(uc.astype(np.float32), 0.8)
    # zincir: yalnız kadraj kenarına değen ya da uca bağlı parçalar (gölge/yansıma lekeleri atılır)
    zz = (A > 0.06) & ~uc
    zl, zn = ndimage.label(ndimage.binary_dilation(zz, iterations=1))
    uc_kom = ndimage.binary_dilation(uc, iterations=3)
    tut = np.zeros_like(zz)
    for i in range(1, zn + 1):
        m = zl == i
        ys_, xs_ = np.nonzero(m)
        if (ys_.min() <= 3 or xs_.min() <= 3 or xs_.max() >= W - 4) and (m & uc_kom).any():
            tut |= m
    A = A * ndimage.binary_dilation(tut, iterations=2)
    alfa = np.maximum(A, ucy)
    renk = np.where(ucy[..., None] > A[..., None], C, rgb)
    kes = np.dstack([renk, alfa * 255]).astype(np.uint8)
    ys, xs = np.nonzero(alfa > 0.03)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    Image.fromarray(kes[y0:y1, x0:x1], "RGBA").save(out / "kesim.png")
    # uzatma
    Ht, Wt = H + PAD_UST, W + 2 * PAD_YAN
    T = np.zeros((Ht, Wt, 4), np.float32)
    bilgi = []
    for m, p0, u in kollar(A, uc):
        L = periyot(A, m, p0, u)
        yy, xx = np.nonzero(m)
        t = (yy - p0[0]) * u[0] + (xx - p0[1]) * u[1]
        s = (t >= 0) & (t < L)
        py, px = yy[s], xx[s]
        pr = np.dstack([rgb, A[..., None] * 255])[py, px]
        i = 1
        while True:
            off = -i * L * u
            ny = np.round(py + off[0]).astype(int) + PAD_UST
            nx = np.round(px + off[1]).astype(int) + PAD_YAN
            ok = (ny >= 0) & (ny < Ht) & (nx >= 0) & (nx < Wt)
            if not ok.any(): break
            # kaynak tuvalin içine düşen kopya pikselleri atla (gerçek zincir zaten orada)
            ic = (ny - PAD_UST >= 0) & (ny - PAD_UST < H) & (nx - PAD_YAN >= 0) & (nx - PAD_YAN < W)
            k = ok & ~ic
            cur = T[ny[k], nx[k]]
            yeni = pr[k]
            upd = yeni[:, 3] > cur[:, 3]
            T[ny[k][upd], nx[k][upd]] = yeni[upd]
            i += 1
            if i > 200: break
        bilgi.append({"p0": p0.tolist(), "u": u.tolist(), "L": int(L)})
    Image.fromarray(np.clip(T, 0, 255).astype(np.uint8), "RGBA").save(out / "uzatma.png")
    json.dump({"kesim_xy": [int(x0 + PAD_YAN), int(y0 + PAD_UST)], "kesim_wh": [int(x1 - x0), int(y1 - y0)],
               "kollar": bilgi}, open(out / "uzatma.json", "w"))
    print(json.dumps(bilgi))


if __name__ == "__main__":
    main()
