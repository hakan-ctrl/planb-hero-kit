#!/usr/bin/env python3
"""Kasım 2026 · AI master (ürün + zemin tek görsel) → şablon formatlarına sahne plakaları.

Master'daki ürün dekupe edilip yalnız konumu ölçülür; görüntü yeniden çizilmez. Her formatta master ölçeklenir ve
kırpılır: ürün şablonun ürün alanına (sabit öğelerden 48 px nefes payı, güvenli alan içinde) oturur, yatayda ortalanır.
Master kadrajı yetmezse kenar aynalanarak uzatılır.

  python kasim2026_sahne.py --marka zen --varyant A --master m.png --data is.json --cikti sahne_zenA [--olcek 1.0]
Çıktı: <fmt>.png, <fmt>_maske.png, sahne.json (urun_kutusu, isilti), _kontrol.jpg
is.json: kasim2026.py ile aynı (urun, price, iddia) + isteğe bağlı "isilti": [[fx, fy, boyut_master_px], ...]
(fx, fy ürün kutusuna göre 0-1; boyut master'daki ürün kesimine göre). Yoksa otomatik tespit.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))
import kasim2026 as K  # noqa: E402


def maske(master: Image.Image) -> np.ndarray:
    """Ürün maskesi (master çözünürlüğünde). Yansıma ve zemin ışıltısı ayıklanır: en büyük bileşen,
    temas çizgisinin altı kesilir."""
    from rembg import new_session, remove
    kucuk = master.copy()
    kucuk.thumbnail((1280, 1280))
    a = np.asarray(remove(kucuk, session=new_session("isnet-general-use")).getchannel("A"))
    a = cv2.resize(a, master.size, interpolation=cv2.INTER_LINEAR)
    m = (a > 110).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, 8)
    if n > 1:
        i = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
        m = (lab == i).astype(np.uint8)
    return m.astype(bool), a


def taban_bul(m: np.ndarray) -> int:
    """Ürün ile zemindeki yansıması tek maske çıkarsa temas çizgisi: maskenin kendisiyle en iyi ayna simetrisi
    verdiği yatay çizgi (yansıma ürünün aynası). Simetri zayıfsa (yansıma ayrık) maskenin altı."""
    ys = np.where(m.any(1))[0]
    y0, y1 = int(ys.min()), int(ys.max())
    h = y1 - y0
    if h < 40:
        return y1
    k = 4  # hız için seyrekleştir
    mm = m[y0:y1 + 1:k].astype(np.float32)
    n = mm.shape[0]
    en_iyi, skor = None, 0.0
    for t in range(int(n * 0.3), int(n * 0.8)):
        d = min(t, n - t - 1, int(n * 0.35))
        if d < 5:
            continue
        ust = mm[t - d:t][::-1]
        alt = mm[t + 1:t + 1 + d]
        kes = (ust * alt).sum()
        bir = np.maximum(ust, alt).sum()
        iou = kes / max(bir, 1)
        if iou > skor:
            skor, en_iyi = iou, t
    return y0 + en_iyi * k if en_iyi is not None and skor > 0.35 else y1


def _yan(Lc: float, Ls: float, n: int) -> np.ndarray:
    """Merkezden uzaklık u (0..n) → kaynak uzaklığı. Başta birebir (türev 1), sonda kaynak şeridi biter."""
    u = np.arange(n, dtype=np.float64) + 0.5
    if Ls >= Lc or Lc <= 0:
        return u
    Ls = max(Ls, 2.0)
    r = Lc / Ls
    t = u / Lc
    if r <= 1.7:
        return u - (Lc - Ls) * t * t
    r = min(r, 3.8)
    e = 0.4
    c = e - 2 + r
    b = 3 - 2 * r - e
    return Ls * (r * t + b * t * t + c * t ** 3)


def eksen(N: int, c0: float, c1: float, s0: float, s1: float, S: int) -> np.ndarray:
    """Tuval ekseni → (ölçeklenmiş) master ekseni. [c0,c1] ↔ [s0,s1] birebir; dışı esnetilir."""
    x = np.arange(N, dtype=np.float64) + 0.5
    m = s0 + (x - c0)
    n0 = int(np.ceil(max(c0, 0)))
    if n0 > 0:
        d = _yan(c0, s0, N)
        sol = x < c0
        m[sol] = s0 - np.interp(c0 - x[sol], np.arange(N) + 0.5, d)
    if c1 < N:
        d = _yan(N - c1, S - s1, N)
        sag = x > c1
        m[sag] = s1 + np.interp(x[sag] - c1, np.arange(N) + 0.5, d)
    return (np.clip(m, 0.5, S - 0.5) - 0.5).astype(np.float32)


SICAK = np.array([255, 214, 140], np.float32)  # sıcak sarı ışık (marka örnekleri: DD altın saten yansıması)


def sicak_yansima(mm: np.ndarray, m: np.ndarray, taban: int, guc: float) -> np.ndarray:
    """Ürünün altındaki zemindeki beyaz/soğuk yansıma ve ışıltıları sıcak sarıya çeker. Ürünün kendisine
    (genişletilmiş maske) dokunmaz; yalnız temas çizgisinin altında, açık ve doygunluğu düşük piksellere uygulanır."""
    import cv2
    a = mm.astype(np.float32)
    H = a.shape[0]
    hsv = cv2.cvtColor(mm, cv2.COLOR_RGB2HSV).astype(np.float32)
    v, sat = hsv[..., 2] / 255, hsv[..., 1] / 255
    beyaz = np.clip((v - 0.55) / 0.35, 0, 1) * np.clip((0.45 - sat) / 0.35, 0, 1)
    # temas çizgisinin biraz üstünden başlayıp yumuşakça artar: yatay sınır çizgisi oluşmaz
    bolge = np.clip((np.arange(H, dtype=np.float32) - (taban - 200)) / 400, 0, 1) ** 1.5
    urun = cv2.dilate(m.astype(np.uint8), np.ones((25, 25), np.uint8)) > 0
    w = beyaz * bolge[:, None] * (~urun) * guc
    w = cv2.GaussianBlur(w, (0, 0), 1.2)[..., None]
    lum = a.mean(2, keepdims=True)
    sicak = np.clip(lum / 255 * SICAK * 1.08, 0, 255)
    return np.clip(a * (1 - w) + sicak * w, 0, 255).astype(np.uint8)


def net_plaka(spec, fmt, base, sc: np.ndarray, Wt: np.ndarray, alt: float, haric=None):
    """Esneyen bölge için marka zemininin net plakası (ufuk ürün tabanına hizalı). Plakanın ince dokusu korunur;
    düşük frekanslı renk/ışık farkı sahnenin esnemeyen bölgesinden ölçülüp yumuşakça dışarı taşınarak plakaya
    eklenir (dikiş ve açık renkli kutu oluşmaz). Düz renk zeminli şablonda None (bulanık esnetme kalır)."""
    import cv2
    z = K.MARKA[spec["marka"]]["zemin"][spec["varyant"]]
    if z.startswith("#"):
        return None
    pl = np.asarray(K.zemin(spec, fmt, base, hedef_y=alt)).astype(np.float32)
    H, W = pl.shape[:2]
    gecerli = (Wt[..., 0] < 0.12).astype(np.float32)
    if haric is not None:  # ürün + yansıması renk farkına girmesin (8 Ara 2026: mavi taş zemini maviye çekiyordu)
        x0, y0, x1, y1 = (int(round(v)) for v in haric)
        gecerli[max(0, y0):max(0, y1), max(0, x0):max(0, x1)] = 0
    if gecerli.sum() < 500:
        return pl
    f = 8  # düşük frekans hesabı küçük ölçekte
    hs, ws = max(1, H // f), max(1, W // f)
    d = cv2.resize((sc.astype(np.float32) - pl), (ws, hs), interpolation=cv2.INTER_AREA)
    g = cv2.resize(gecerli, (ws, hs), interpolation=cv2.INTER_AREA)
    sig = max(ws, hs) / 6
    num = cv2.GaussianBlur(d * g[..., None], (0, 0), sig)
    den = cv2.GaussianBlur(g, (0, 0), sig)[..., None]
    ort = (d * g[..., None]).sum((0, 1)) / max(g.sum(), 1)
    kor = np.where(den > 1e-3, num / np.maximum(den, 1e-3), ort)
    kor = cv2.GaussianBlur(kor, (0, 0), sig / 2)
    kor = cv2.resize(kor, (W, H), interpolation=cv2.INTER_CUBIC)
    return np.clip(pl + kor, 0, 255)


def detay_aktar(sc, mk, pl, Wm, W, ak=None):
    """Zemin = marka zemini (tamamı). AI sahnesinden yalnız ürün (maske) ve ürünün zemine bıraktığı yerel detay
    (yansıma, ışıltı, temas gölgesi) aktarılır: AI'nın kendi yumuşak zemini (ürün hariç, büyük bulanıklık) çıkarılıp
    kalan fark plakaya eklenir. AI'nın çizdiği ışık hüzmeleri ve ton plakaya taşınmaz; pencere/elips görünmez.

    11 Ara 2026 (kenar çizgisi): ak (yumuşak dekupe alfası) verilirse kenar pikselleri AI zemininden arındırılır
    (s + (1-a)(plaka - yerel AI zemini)); ürünün hemen çevresindeki (~25 px) AI parlaklığı plakaya taşınmaz,
    yalnız ürün altındaki yansıma bandında taşınır. Böylece ürün çevresinde açık renkli hale kalmaz."""
    s = sc.astype(np.float32)
    urun = cv2.dilate(mk, np.ones((9, 9), np.uint8)).astype(np.float32) / 255
    disari = 1 - urun
    sig = 0.07 * W
    zem = cv2.GaussianBlur(s * disari[..., None], (0, 0), sig) / np.maximum(cv2.GaussianBlur(disari, (0, 0), sig), 1e-3)[..., None]
    fark = (s - zem) * disari[..., None]
    if ak is None:
        alt = pl + fark * Wm[..., None]
        al = cv2.GaussianBlur(cv2.dilate(mk, np.ones((3, 3), np.uint8)).astype(np.float32) / 255, (0, 0), 1.2)[..., None]
        return np.clip(alt * (1 - al) + s * al, 0, 255).astype(np.uint8)
    d = cv2.distanceTransform((mk < 128).astype(np.uint8), cv2.DIST_L2, 5)
    halka = np.clip((d - 4) / 22, 0, 1)
    ys = np.where(mk.max(1) > 128)[0]
    if len(ys):
        yb = ys.max()
        rr = np.arange(mk.shape[0], dtype=np.float32)
        halka = np.maximum(halka, np.clip((rr - (yb - 0.02 * W)) / (0.02 * W), 0, 1)[:, None])
    alt = pl + fark * halka[..., None] * Wm[..., None]
    sig2 = 0.012 * W
    zem2 = cv2.GaussianBlur(s * disari[..., None], (0, 0), sig2) / np.maximum(cv2.GaussianBlur(disari, (0, 0), sig2), 1e-3)[..., None]
    w2 = np.clip(cv2.GaussianBlur(disari, (0, 0), sig2) * 3, 0, 1)[..., None]
    zl = zem2 * w2 + zem * (1 - w2)
    a = (ak.astype(np.float32) / 255) * (cv2.dilate(mk, np.ones((3, 3), np.uint8)).astype(np.float32) / 255)
    a = np.maximum(a, cv2.erode(mk, np.ones((5, 5), np.uint8)).astype(np.float32) / 255)
    a = cv2.GaussianBlur(a, (0, 0), 0.6)[..., None]
    out = np.where(a > 0.999, s, s + (1 - a) * (alt - zl))
    out = np.where(a > 0.02, out, alt)
    return np.clip(out, 0, 255).astype(np.uint8)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--marka", required=True)
    ap.add_argument("--varyant", required=True)
    ap.add_argument("--master", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--cikti", required=True)
    ap.add_argument("--olcek", type=float, default=1.0)
    ap.add_argument("--bosluk", type=int, help="ürün altı ile ilk sabit öğe arası px (varsayılan A 80, B 130)")
    ap.add_argument("--genislik", type=int, help="ürün genişliği üst sınırı px")
    ap.add_argument("--taban", type=int, help="master'da temas çizgisi y (elle)")
    ap.add_argument("--kutu", help="master'da ürün kutusu x0,y0,x1,y1 (elle; kolyede yalnız pendant, küpede çift, "
                    "bileklikte tüm halka). Kutudaki tüm maske bileşenleri alınır, taban = y1")
    ap.add_argument("--sicak", type=float, default=0.75, help="zemindeki beyaz yansıma/ışıltıları sıcak sarıya çekme gücü 0-1 (marka geri bildirimi 3 Ara 2026)")
    ap.add_argument("--zemin-modu", dest="zemin_modu", default="detay", choices=["detay", "elips"],
                    help="detay (8 Ara 2026, varsayılan): zeminin tamamı marka dosyası, AI'dan yalnız ürün + yansıma/ışıltı/gölge "
                         "detayı aktarılır (AI zemini ile marka zemini arasında pencere/ton farkı oluşmaz). elips: eski yöntem")
    ap.add_argument("--kenar", default="arindir", choices=["arindir", "eski"],
                    help="detay modunda ürün kenarı: arindir (11 Ara 2026, varsayılan; açık renkli hale kalmaz) ya da eski")
    ap.add_argument("--kapat", type=int, default=0, help="maskede kapanış çekirdeği px (açık tonlu ürün uçlarında delik kalıyorsa, ör. 13)")
    ap.add_argument("--haric-maske", dest="haric_maske", help="master boyutunda PNG; beyaz bölge üründen çıkarılır (ör. yüzük içinden görünen AI zemini)")
    ap.add_argument("--zemin-dolgu", dest="zemin_dolgu", type=int, default=1, help="esneyen bölgeyi marka zemininin net plakasıyla doldur (1) ya da bulanık esnet (0)")
    a = ap.parse_args()
    M = K.MARKA[a.marka]
    base = ROOT / "brands" / M["dir"]
    spec = json.loads((base / "kasim2026" / f"sablon_{a.varyant}.json").read_text(encoding="utf-8"))
    data = json.loads(Path(a.data).read_text(encoding="utf-8"))
    out = Path(a.cikti)
    out.mkdir(parents=True, exist_ok=True)
    master = Image.open(a.master).convert("RGB")
    m, alfa = maske(master)
    if a.kutu:  # 8 Ara 2026: otomatik maske küpe çiftinde tek küpeyi, kolyede zinciri, bileklikte yarım halkayı alıyordu
        x0, y0, x1, y1 = (int(v) for v in a.kutu.split(","))
        m = np.zeros(alfa.shape, bool)
        m[y0:y1, x0:x1] = alfa[y0:y1, x0:x1] > 110
        ys, xs = np.where(m)
        m[:, :] = False
        m[ys.min():y1, x0:x1] = alfa[ys.min():y1, x0:x1] > 110
    taban = a.taban or (int(a.kutu.split(",")[3]) - 1 if a.kutu else taban_bul(m))
    m[taban + 1:] = False
    if a.kapat:  # açık tonlu ürünlerde dekupe deliklerini kapat (11 Ara 2026, Kar Tanesi kol uçları)
        from scipy.ndimage import binary_fill_holes
        ker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (a.kapat, a.kapat))
        m = binary_fill_holes(cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, ker).astype(bool))
        m[taban + 1:] = False
    if a.haric_maske:  # yüzük içinden görünen AI zemini üründen çıkar (11 Ara 2026, Oval Tektaş)
        m &= ~(np.asarray(Image.open(a.haric_maske).convert("L")) > 127)
    ys, xs = np.where(m)
    bx0, by0, bx1, by1 = xs.min(), ys.min(), xs.max() + 1, taban + 1
    pw0, ph0 = bx1 - bx0, by1 - by0
    print(f"master {master.size} ürün kutusu {bx0},{by0},{pw0},{ph0} taban {taban}")
    data["_oran"] = pw0 / ph0  # rozetli işlerde ürün kutusu seçimi için (K.hedef_alan)
    # ışıltı noktaları (master px)
    if data.get("isilti"):
        nokt = [(bx0 + fx * pw0, by0 + fy * ph0, s) for fx, fy, s in data["isilti"]]
    else:
        from sahne import otomatik_isilti
        cut = master.crop((bx0, by0, bx1, by1)).convert("RGBA")
        cut.putalpha(Image.fromarray((m[by0:by1, bx0:bx1] * 255).astype(np.uint8)))
        nokt = [(bx0 + fx * pw0, by0 + fy * ph0, s) for fx, fy, s in otomatik_isilti(cut)]
    mm = np.asarray(master)
    if a.sicak > 0:
        mm = sicak_yansima(mm, m, taban, a.sicak)
        Image.fromarray(mm).save(out / "_master_sicak.jpg", quality=90)
    sj = {"master": str(a.master), "urun_master": [int(bx0), int(by0), int(pw0), int(ph0)], "taban": int(taban), "formatlar": {}}
    kontrol = []
    for fmt, (W, H) in K.FORMATS.items():
        # ürün kullanılabilir alanı doldurur (2 Ara 2026): yanlarda güvenli alan, üstte güvenli kenar,
        # altta ilk sabit öğe - bos (yansıma payı; A 80, B 130). Yatayda tuval ortası, dikeyde alan ortası.
        bos = a.bosluk if a.bosluk is not None else (80 if a.varyant == "A" else 130)
        A = K.hedef_alan(spec, fmt, data, base, bos)
        A["W"] = W
        if a.genislik:
            A["x0"], A["x1"] = max(A["x0"], W / 2 - a.genislik / 2), min(A["x1"], W / 2 + a.genislik / 2)
        k, (kx0, ky0) = K.sigdir(A, pw0, ph0, a.olcek)
        alt = ky0 + ph0 * k
        ox = kx0 - bx0 * k
        oy = ky0 - by0 * k
        kucuk = cv2.resize(mm, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
        SH, SW = kucuk.shape[:2]
        py = 0.04 * pw0 * k
        # ürün + yansıma bölgesi tek ölçek; dışı master'ın kendi kenar şeritleri yumuşakça esnetilerek tuvale yayılır
        mapx = eksen(W, ox + bx0 * k - py, ox + bx1 * k + py, bx0 * k - py, bx1 * k + py, SW)
        mapy = eksen(H, oy + by0 * k - py, oy + by1 * k + 0.45 * ph0 * k, by0 * k - py, by1 * k + 0.45 * ph0 * k, SH)
        MX, MY = np.meshgrid(mapx, mapy)
        sc = cv2.remap(kucuk, MX, MY, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        # esneyen bölgede zemin ışıltıları uzamasın: esneme oranı arttıkça yumuşatılmış zemine geçilir;
        # yansıma da yazıya girmeden söner (ajans örneklerinde yansıma yazının üstünde biter)
        def agirlik(mp):
            g = np.gradient(mp.astype(np.float64))
            return np.clip((1 / np.maximum(g, 1e-3) - 1.1) / 0.7, 0, 1)
        wx, wy = agirlik(mapx), agirlik(mapy)
        yy = np.arange(H, dtype=np.float64)
        y0f, y1f = alt + 0.55 * bos, A["alt_sabit"] + K.NEFES + 30
        wr = np.clip((yy - y0f) / max(y1f - y0f, 1), 0, 1) * 0.9
        wy = np.maximum(wy, wr)
        Wt = np.maximum(wx[None, :], wy[:, None])
        Wt = cv2.GaussianBlur(Wt, (0, 0), 40 if a.zemin_dolgu else 12)[..., None]  # net plakaya geçiş geniş olsun, dikiş görünmesin
        if a.zemin_dolgu and not K.MARKA[a.marka]["zemin"][a.varyant].startswith("#"):
            # master yalnız ürün + yansıma çevresindeki yumuşak elipste kalır; dışı net marka zemini.
            # Dikdörtgen esneme sınırı (açık renkli kutu) görünmez.
            ux0, uy0 = ox + bx0 * k, oy + by0 * k
            uw, uh = pw0 * k, (by1 - by0 + 0.45 * ph0) * k
            cx, cy = ux0 + uw / 2, uy0 + uh / 2
            rx, ry = uw / 2 * 1.25 + 40, uh / 2 * 1.25 + 40
            XX, YY = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
            r = np.sqrt(((XX - cx) / rx) ** 2 + ((YY - cy) / ry) ** 2)
            Wm = np.clip((1.25 - r) / 0.35, 0, 1)
            Wt = np.maximum(Wt, (1 - Wm)[..., None])
        hx0, hy0 = ox + bx0 * k - 20, oy + by0 * k - 20
        haric = (hx0, hy0, ox + bx1 * k + 20, oy + by1 * k + 0.6 * ph0 * k)
        plaka = net_plaka(spec, fmt, base, sc, Wt, alt, haric) if a.zemin_dolgu else None
        yumusak = plaka if plaka is not None else cv2.GaussianBlur(sc, (0, 0), 30)
        Mx = np.array([[1 / k, 0, -ox / k], [0, 1 / k, -oy / k]], np.float32)
        mk = cv2.warpAffine((m * 255).astype(np.uint8), Mx, (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP,
                            borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        if a.zemin_modu == "detay" and a.zemin_dolgu and not K.MARKA[a.marka]["zemin"][a.varyant].startswith("#"):
            ak = None
            if a.kenar == "arindir":
                ak = cv2.warpAffine(alfa.astype(np.uint8), Mx, (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP,
                                    borderMode=cv2.BORDER_CONSTANT, borderValue=0)
            sc = detay_aktar(sc, mk, np.asarray(K.zemin(spec, fmt, base, hedef_y=alt)).astype(np.float32), Wm, W, ak)
        else:
            sc = np.clip(sc * (1 - Wt) + yumusak * Wt, 0, 255).astype(np.uint8)
        Image.fromarray(sc).save(out / f"{fmt}.png")
        Image.fromarray(mk).save(out / f"{fmt}_maske.png")
        kut = [round(ox + bx0 * k), round(oy + by0 * k), round(pw0 * k), round(ph0 * k)]
        isl = [[(x - bx0) / pw0, (y - by0) / ph0, s * k] for x, y, s in nokt]
        # dışarıdan gelen ayna bölge oranı (uyarı için)
        ayna = SW < W or oy > 0 or oy + SH < H
        sj["formatlar"][fmt] = {"urun_kutusu": kut, "isilti": isl, "olcek": float(k), "esnetme": bool(ayna)}
        # kontrol: maske + kutu + ışıltı
        kim = Image.fromarray(sc).convert("RGB")
        d = ImageDraw.Draw(kim)
        d.rectangle([kut[0], kut[1], kut[0] + kut[2], kut[1] + kut[3]], outline=(0, 255, 0), width=3)
        for i, (fx, fy, s) in enumerate(isl):
            cx, cy, r = kut[0] + fx * kut[2], kut[1] + fy * kut[3], s / 2
            d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(255, 0, 0) if i == 0 else (0, 200, 255), width=3)
        lay, _ = K.katman(spec, fmt, data, base)
        kim = kim.convert("RGBA")
        lay2 = lay.copy()
        lay2.putalpha(Image.fromarray((np.asarray(lay.getchannel("A")) * 0.6).astype(np.uint8)))
        kim.alpha_composite(lay2)
        kim = kim.convert("RGB")
        kim.thumbnail((400, 712))
        kontrol.append(kim)
        print(fmt, "kutu", kut, "ölçek %.3f" % k, "esnetme" if ayna else "")
    (out / "sahne.json").write_text(json.dumps(sj, ensure_ascii=False, indent=1), encoding="utf-8")
    s = Image.new("RGB", (sum(i.width for i in kontrol) + 20, max(i.height for i in kontrol)), "white")
    x = 0
    for i in kontrol:
        s.paste(i, (x, 0))
        x += i.width + 10
    s.save(out / "_kontrol.jpg", quality=82)


if __name__ == "__main__":
    main()
