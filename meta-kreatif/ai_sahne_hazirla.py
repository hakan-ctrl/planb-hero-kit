#!/usr/bin/env python3
"""Tek AI master sahnesinden (ürün + ışık + zemin hazır, 9:16) şablonun 3 formatına sahne plakası üretir.

Şablon sabit kalır: ürün, şablonun 'uretim.urun_alani' kutusuna oturur (alt kenar = taban, cx'e ortalı,
yükseklik = pay × (taban − ust), rozet 'kacin' dairelerine değmez). 9:16'daki 'kaydir' zaten uygulanır:
çıktı plakalar son kanvas koordinatındadır, is_isle --sahne ile metin katmanı doğrudan üstüne biner.

  python ai_sahne_hazirla.py --master master.png --sablon brands/blue-diamond/sablon_ekim26.json --cikti dir/
      [--pay 0.88] [--yansima 0.45] [--taban-y 2100]

Adımlar: ISNet maske (ürün + yansıma) -> temas çizgisi (maske genişliğinin bel noktası) -> ürün kutusu ->
yansıma kısılır (metin okunurluğu) -> format başına ölçek + kırpım -> ışıltı noktaları.
Çıktı: <cikti>/sahne_{fmt}.png + sahne.json"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))
from render import CANVAS  # noqa: E402
from yerlesim import ayar_al, bosluk_raporu, coz, guvenli_alan, kontrol_gorseli, sabit_katman, sabit_oge_uyarilari, yasak_bolge  # noqa: E402


FORMATS = ("1x1", "4x5", "9x16")


def maske(master: Image.Image, cache: Path) -> np.ndarray:
    if cache.exists():
        m = Image.open(cache).convert("L")
        if m.size == master.size:
            return np.asarray(m)
    from rembg import new_session, remove
    m = remove(master.convert("RGB"), session=new_session("isnet-general-use"), only_mask=True, post_process_mask=False)
    m.save(cache)
    return np.asarray(m)


def kaide_ayir(img: np.ndarray, m: np.ndarray, b_min: float) -> tuple[np.ndarray, float]:
    """Kaideli sahne (Zen, 17 Eki 2026): ISNet yüzükle kaideyi tek parça alabilir. Kaide mat ve sıcak renkli
    (LAB b* ≈ 14), yüzük nötr (b* ≈ 1): maskedeki sıcak renkli büyük bölgeler kaidedir, maskeden çıkar.
    Küçük sıcak lekeler (rose gold amblem, gravür) üründe kalır. Şablon: uretim.ai.hazirla.kaide_lab_b.
    Dönüş: yeni maske (0..255) + çıkarılan oran."""
    lab = cv2.cvtColor(img, cv2.COLOR_RGB2LAB).astype(np.float32)
    bb = cv2.GaussianBlur(lab[..., 2] - 128, (0, 0), 3)
    on = m > 128
    sicak = cv2.morphologyEx((on & (bb > b_min)).astype(np.uint8), cv2.MORPH_OPEN, np.ones((7, 7), np.uint8))
    n, lab_, st, _ = cv2.connectedComponentsWithStats(sicak)
    kaide = np.zeros(on.shape, bool)
    for i in range(1, n):
        if st[i, cv2.CC_STAT_AREA] > on.sum() * 0.02:
            kaide |= lab_ == i
    if not kaide.any():
        return m, 0.0
    kaide = cv2.dilate(kaide.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    out = np.where(kaide & (bb > b_min * 0.6), 0, m).astype(np.uint8)  # kenar geçişi: yalnız sıcak pikseller
    return out, float(1 - (out > 128).sum() / max(1, on.sum()))


def urun_kutusu(m: np.ndarray, taban_y: int | None = None):
    """Maskenin en büyük parçası = ürün (+ altında yansıması). Temas çizgisi: ürün ile yansımasının birleştiği bel
    (genişliği iki yanındakilerden belirgin dar satır). Yansıma yoksa maskenin altı."""
    b = (m > 128).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(b)
    if n < 2:
        raise ValueError("Ürün maskesi boş")
    k = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
    b = lab == k
    ys = np.nonzero(b.any(1))[0]
    y0, y1 = int(ys.min()), int(ys.max())
    if taban_y is None:
        w = np.array([np.ptp(np.nonzero(r)[0]) if r.any() else 0 for r in b[y0:y1 + 1]], np.float32)
        if len(w) > 15:
            w = np.convolve(w, np.ones(9) / 9, mode="same")
        lo, hi = int(len(w) * 0.35), int(len(w) * 0.85)
        taban_y = y1
        if hi > lo:
            i = lo + int(np.argmin(w[lo:hi]))
            if w[i] < 0.6 * w[:i].max() and w[i] < 0.75 * w[i:].max():  # gerçek bel: iki yanı da daha geniş
                taban_y = y0 + i
    rows = b[y0:taban_y + 1]
    xs = np.nonzero(rows.any(0))[0]
    return {"x0": int(xs.min()), "x1": int(xs.max()), "y0": y0, "taban": int(taban_y), "maske": b}


def bosluk_temizle(img: np.ndarray, b: np.ndarray, kutu) -> tuple[np.ndarray, float]:
    """ISNet bazen yüzüğün iç boşluğunu (arkadaki lacivert zemini) ürün sayar; renk düzeltme o zemini griye çevirir,
    yerleşim de boşluğu ürün sanar. Boşluk: maskenin içinde zemin rengine benzeyen (içeri boyanmış zemin tahminiyle
    ΔE<22), koyu (L<30), büyük leke tohumları; sınır GrabCut ile netleşir (parlak metal kesin ürün).
    Dönüş: temizlenmiş maske, çıkarılan oran."""
    rx0, ry0, rw, rh = kutu
    H_, W_ = b.shape
    q = 4
    small = cv2.resize(img, (W_ // q, H_ // q), interpolation=cv2.INTER_AREA)
    mb = cv2.dilate(cv2.resize(b.astype(np.uint8), (small.shape[1], small.shape[0]), interpolation=cv2.INTER_NEAREST),
                    np.ones((5, 5), np.uint8))
    bg = cv2.resize(cv2.inpaint(small, mb * 255, 9, cv2.INPAINT_TELEA), (W_, H_), interpolation=cv2.INTER_LINEAR)
    lab = cv2.cvtColor(img, cv2.COLOR_RGB2LAB).astype(np.float32)
    lbg = cv2.cvtColor(bg, cv2.COLOR_RGB2LAB).astype(np.float32)
    L = lab[..., 0] * 100 / 255
    dE = np.sqrt(((lab - lbg) ** 2).sum(2))
    cand = cv2.morphologyEx(((b > 0) & (L < 30) & (dE < 22)).astype(np.uint8), cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))
    n, lab_, st, _ = cv2.connectedComponentsWithStats(cand)
    seed = np.zeros(cand.shape, bool)
    for i in range(1, n):
        if st[i, cv2.CC_STAT_AREA] > (rw * 0.08) ** 2:
            seed |= lab_ == i
    if not seed.any():
        return b, 0.0
    pad = 40
    x0, y0, x1, y1 = max(0, rx0 - pad), max(0, ry0 - pad), min(W_, rx0 + rw + pad), min(H_, ry0 + rh + pad)
    c = np.ascontiguousarray(img[y0:y1, x0:x1])
    bb, sd, LL = b[y0:y1, x0:x1] > 0, seed[y0:y1, x0:x1], L[y0:y1, x0:x1]
    cs = cv2.resize(c, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
    rs = lambda m: cv2.resize(m.astype(np.uint8), (cs.shape[1], cs.shape[0]), interpolation=cv2.INTER_NEAREST).astype(bool)  # noqa: E731
    bq, sq = rs(bb), rs(cv2.erode(sd.astype(np.uint8), np.ones((9, 9), np.uint8)))
    Lq = cv2.resize(LL, (cs.shape[1], cs.shape[0]))
    gm = np.full(bq.shape, cv2.GC_PR_FGD, np.uint8)
    gm[~bq] = cv2.GC_BGD
    gm[sq] = cv2.GC_BGD
    gm[bq & (Lq > 55)] = cv2.GC_FGD
    cv2.grabCut(cs[..., ::-1].copy(), gm, None, np.zeros((1, 65)), np.zeros((1, 65)), 4, cv2.GC_INIT_WITH_MASK)
    fg = cv2.resize(((gm == cv2.GC_FGD) | (gm == cv2.GC_PR_FGD)).astype(np.uint8), (c.shape[1], c.shape[0]),
                    interpolation=cv2.INTER_LINEAR) > 0
    out = b.copy()
    out[y0:y1, x0:x1] = np.where(bb & ~fg, 0, out[y0:y1, x0:x1])
    return out, float(1 - (out > 0).sum() / max(1, (b > 0).sum()))


def renkli_tas_maskesi(shape, noktalar, ox: int, oy: int) -> np.ndarray:
    """'x,y,yarıçap;...' (dekupe pikseli) -> master boyutunda yumuşak kenarlı koruma maskesi (0..1).
    Safir/yakut/zümrüt gibi büyük renkli taşlar: taşın kendi rengi ürünün rengidir, nötrlenmez."""
    M = np.zeros(shape, np.float32)
    for p in noktalar.split(";"):
        x, y, r = (float(v) for v in p.split(","))
        cv2.circle(M, (int(round(ox + x)), int(round(oy + y))), int(round(r)), 1.0, -1)
    return cv2.GaussianBlur(M, (0, 0), 2.0)


def renk_duzelt(img: np.ndarray, b: np.ndarray, ring_w: int, kalan: float = 0.3,
                koru_ek: np.ndarray | None = None) -> tuple[np.ndarray, dict]:
    """Üründeki mavi ışık yansımasını nötrler (Sahip, 17 Eki 2026: "ürünün rengini mavi yapmışsın").
    Lacivert stüdyo ışığı beyaz altını ve pırlantayı maviye boyuyor; gerçek ürün nötr gümüş-beyaz.
    - Yalnız ürün maskesinde (kenarı yumuşatılmış), yalnız mavi yöndeki renk (LAB b<0) 'kalan' oranına iner,
      mor/pembe kayma (a) %85 azalır; sıcak renkler (rose gold kalpler) dokunulmaz.
    - Küçük, yoğun mavi lekeler (gravürdeki mavi pırlanta gibi renkli taşlar) korunur.
    Dönüş: düzeltilmiş görüntü (float RGB) + önce/sonra ölçüm."""
    rgb = np.clip(img, 0, 255).astype(np.uint8)
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).astype(np.float32)
    A, B = lab[..., 1] - 128, lab[..., 2] - 128
    m = cv2.GaussianBlur(cv2.dilate(b.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(np.float32), (0, 0), 2.0)
    w = np.clip(-B / 6.0, 0, 1)  # mavi yön ağırlığı (b<0), yumuşak geçiş
    # renkli taş koruması: yoğun mavi (b < -16), küçük ve toplu leke
    koyu = ((B < -16) & (b > 0)).astype(np.uint8)
    n, lab_id, st, _ = cv2.connectedComponentsWithStats(koyu)
    koru = np.zeros(B.shape, np.float32)
    limit = (ring_w * 0.035) ** 2
    for i in range(1, n):
        x, y, ww, hh, area = st[i]
        if area <= limit and 0.5 <= ww / max(hh, 1) <= 2.0 and area >= 0.45 * ww * hh:
            koru[lab_id == i] = 1
    koru = cv2.GaussianBlur(cv2.dilate(koru, np.ones((5, 5), np.uint8)), (0, 0), 1.5)
    if koru_ek is not None:  # işe özel renkli taş (safir vb.): elle verilen bölge
        koru = np.maximum(koru, koru_ek)
    g = m * w * (1 - koru)
    lab[..., 2] = 128 + B * (1 - (1 - kalan) * g)
    lab[..., 1] = 128 + A * (1 - 0.85 * g)  # mavi ışığın mor/pembe kayması da alınır
    out = cv2.cvtColor(np.clip(lab, 0, 255).astype(np.uint8), cv2.COLOR_LAB2RGB).astype(np.float32)
    sel = b > 0
    olc = {"once_b": round(float(B[sel].mean()), 1),
           "sonra_b": round(float((lab[..., 2] - 128)[sel].mean()), 1), "korunan_leke": int(koru.max() > 0.5)}
    return out, olc


def yansima_kis(img: np.ndarray, b: np.ndarray, taban: int, ring_w: int, oran: float, bulanik: float = 0.035,
                ring_h: int | None = None) -> np.ndarray:
    """Temas çizgisinin altındaki yansımayı yumuşatır ve kısar (gerçek parlak zemindeki gibi):
    - bulanıklık temas noktasında az, aşağı indikçe artar (sigma ≈ bulanik × ürün genişliği);
    - parlak yapı morfolojik açma ile zeminden ayrılır, yalnız fark azaltılır (zemin kararmaz);
      kalan şiddet temas noktasında 'oran', aşağıda daha da azalır. oran=1 ve bulanik=0 dokunmaz."""
    if oran >= 0.999 and bulanik <= 0:
        return img
    ring_h = ring_h or ring_w
    r = np.zeros(b.shape, np.float32)
    r[taban:] = b[taban:]
    # ISNet yansımayı çoğu zaman maskeye almaz: ürün silueti temas çizgisinde aynalanıp bölgeye eklenir
    y0 = max(0, taban - ring_h + 1)
    ayna = b[y0:taban + 1][::-1].astype(np.float32)
    n = min(len(ayna), b.shape[0] - taban)
    r[taban:taban + n] = np.maximum(r[taban:taban + n], ayna[:n])
    pad = max(9, int(ring_w * 0.10)) | 1
    r = cv2.GaussianBlur(cv2.dilate(r, np.ones((pad, pad), np.uint8)), (0, 0), pad / 2)
    yy = np.arange(b.shape[0], dtype=np.float32)
    ramp = np.clip((yy - taban) / max(1, ring_w * 0.04), 0, 1)[:, None]  # temas noktası korunur
    d = np.clip((yy - taban) / ring_h, 0, 1)[:, None]  # temas noktasından uzaklık (ürün boyu oranında)
    r *= ramp
    # zemin tahmini, bulanıklaştırmadan ÖNCE: ince parlak yansıma bantları açma ile silinir
    ks = max(15, int(ring_w * 0.10)) | 1
    bg = cv2.morphologyEx(img, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (ks, ks)))
    bg = np.minimum(cv2.GaussianBlur(bg, (0, 0), ks / 3), img)
    refl = img - bg  # yalnız yansımanın kendi ışığı
    if bulanik > 0:
        sig = max(2.0, ring_w * bulanik)
        b1 = cv2.GaussianBlur(refl, (0, 0), sig * 0.35)
        b2 = cv2.GaussianBlur(refl, (0, 0), sig)
        w = np.clip(d * 1.6, 0, 1)[..., None]
        refl_b = b1 * (1 - w) + b2 * w
    else:
        refl_b = refl
    kalan = (oran * (1 - 0.55 * d))[..., None]
    rr = r[..., None]
    return img * (1 - rr) + (bg + refl_b * kalan) * rr


def tas_isiltilari(cut: Image.Image, n=5):
    """Yüzük dekupesinde ışıltı noktaları, yalnız taşların üstünde. Dönüş: [(fx, fy, isilti_boyu_px)], ilk = ana taş.
    - Ana taş: şablon açısında (yatık yüzük, yukarıdan) taş üst-ortada; üst %40 × orta %40 penceresindeki en parlak
      fasetli bölge, çapı parlak lekenin genişliğinden.
    - Omuz taşları: parlak + fasetli doku (yerel sapma yüksek, gradyan yönü dağınık; metal parlaması tek yönlü bant),
      ana taştan ve birbirinden en az bir taş çapı uzak, parlaklık sırasıyla.
    Otomatik tespit yaklaşık: _isilti_kontrol.jpg ile kontrol edilir, gerekirse --isilti-elle."""
    a = np.asarray(cut.convert("RGBA")).astype(np.float32)
    al = a[..., 3] / 255
    L = a[..., :3] @ np.array([0.299, 0.587, 0.114], np.float32)
    H, W = L.shape
    w = max(5, int(W * 0.012) | 1)
    mu = cv2.blur(L, (w, w))
    sd = np.sqrt(np.clip(cv2.blur(L * L, (w, w)) - mu * mu, 0, None))
    gx, gy = cv2.Sobel(L, cv2.CV_32F, 1, 0), cv2.Sobel(L, cv2.CV_32F, 0, 1)
    jxx, jyy, jxy = (cv2.blur(v, (2 * w + 1, 2 * w + 1)) for v in (gx * gx, gy * gy, gx * gy))
    coh = np.sqrt((jxx - jyy) ** 2 + 4 * jxy ** 2) / (jxx + jyy + 1e-3)
    inside = cv2.erode((al > 0.9).astype(np.uint8), np.ones((w, w), np.uint8)).astype(np.float32)
    score = cv2.GaussianBlur((mu / 255) * (sd / 64) * (1 - coh) * inside, (0, 0), w / 2)
    # ana taş
    y0, y1, x0, x1 = 0, int(H * 0.40), int(W * 0.30), int(W * 0.70)
    win = cv2.GaussianBlur(mu, (0, 0), w)[y0:y1, x0:x1] * inside[y0:y1, x0:x1]
    my, mx = np.unravel_index(int(np.argmax(win)), win.shape)
    my, mx = my + y0, mx + x0
    bright = (mu > np.percentile(mu[inside > 0], 90)).astype(np.uint8)
    k, lab = cv2.connectedComponents(bright)
    cap = W * 0.12
    yy, xx = np.ogrid[:H, :W]
    if lab[my, mx] > 0:
        blob = lab == lab[my, mx]
        xs = np.nonzero(blob.any(0))[0]
        cap = float(np.clip(xs.max() - xs.min(), W * 0.06, W * 0.25))
        # merkez: en parlak nokta değil, çevresindeki fasetli bölgenin ağırlık merkezi (taşın ortası)
        yakin = ((yy - my) ** 2 + (xx - mx) ** 2 < (cap * 0.6) ** 2) & (score > score.max() * 0.1) & blob
        if yakin.sum() > 10:
            ys_, xs_ = np.nonzero(yakin)
            wts = score[ys_, xs_]
            my, mx = int(np.average(ys_, weights=wts)), int(np.average(xs_, weights=wts))
    pts = [(mx / W, my / H, cap * 2.4, cap)]
    # omuz taşları: taş ölçeğinde (çapın ~1/3'ü) bulanıklaştırılmış skorun tepeleri = taş merkezleri
    # (tırnak boncukları ve faset parıltıları taş ölçeğinde yumuşar)
    pave = max(w * 2.0, cap * 0.22)
    s = cv2.GaussianBlur(score, (0, 0), pave / 3)
    s[(yy - my) ** 2 + (xx - mx) ** 2 < (cap * 0.75) ** 2] = 0
    score = s
    for _ in range(n - 1):
        y, x = np.unravel_index(int(np.argmax(s)), s.shape)
        if s[y, x] <= score.max() * 0.15:
            break
        pts.append((x / W, y / H, pave * 5.5, pave))
        s[(yy - y) ** 2 + (xx - x) ** 2 < (pave * 1.6) ** 2] = 0
    return [(round(float(fx), 4), round(float(fy), 4), float(sz), float(c)) for fx, fy, sz, c in pts]


def isilti_kontrol(cut: Image.Image, gl, path: Path):
    from PIL import ImageDraw
    v = Image.new("RGB", cut.size, (0, 8, 30))
    v.paste(cut.convert("RGB"), mask=cut.getchannel("A"))
    d = ImageDraw.Draw(v)
    for i, (fx, fy, sz, cap) in enumerate(gl):
        x, y, r = fx * cut.width, fy * cut.height, cap / 2
        d.ellipse([x - r, y - r, x + r, y + r], outline=(255, 60, 60) if i == 0 else (60, 255, 120), width=3)
        d.text((x + r + 4, y - 8), str(i), fill=(255, 255, 0))
    v.save(path, quality=88)


def urunsuz_zemin(img: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Ürün maskesini (genişletilmiş) çeyrek çözünürlükte Telea ile boyar; maske dışı pikseller aynen kalır."""
    if not b.any():
        return img
    H, W = img.shape[:2]
    q = 4
    m = cv2.dilate(b.astype(np.uint8), np.ones((25, 25), np.uint8))
    small = cv2.resize(np.clip(img, 0, 255).astype(np.uint8), (W // q, H // q), interpolation=cv2.INTER_AREA)
    ms = cv2.dilate(cv2.resize(m, (W // q, H // q), interpolation=cv2.INTER_NEAREST), np.ones((3, 3), np.uint8))
    bos = cv2.resize(cv2.inpaint(small, ms * 255, 9, cv2.INPAINT_TELEA), (W, H), interpolation=cv2.INTER_LINEAR)
    out = img.astype(np.float32).copy()
    out[m > 0] = bos[m > 0]
    return out


def genislet(img: np.ndarray, b: np.ndarray, L: int, T: int, R: int, B: int, alt_bant_y: int, seed=5):
    """Master'ı yerelde (kredisiz) büyütür; ürün piksellerine dokunulmaz. Zemin odak dışı olduğu için:
    kenar satır/sütunları aynalanır (dikişte süreklilik), dikişten uzaklaştıkça güçlü bulanıklığa geçilir
    (ayna yapısı kaybolur), yeni kenarlara doğru hafif kararır, orijinal gren eklenir.
    Alt: yansımanın bittiği yerden (alt_bant_y) aşağısı yapısız koyu banttır; uzatma yalnız bu bantla yapılır
    (yansıma ikinci kez görünmez)."""
    H, W = img.shape[:2]
    # Aynalanan kenar bantlarında ürün parçası olmasın (kolye zinciri gibi kenara yakın ürünlerde 'hayalet' kopya
    # çıkıyordu, 18 Eki 2026): aynalama ve bulanıklık kaynağı ürünü boyanıp silinmiş kopyadır; ürün yine orijinalden.
    a = urunsuz_zemin(img, b)
    if B > 0:
        band = a[alt_bant_y:]
        reps, parts, flip = [], 0, True
        while parts < B:
            seg = band[::-1] if flip else band
            reps.append(seg)
            parts += len(seg)
            flip = not flip
        a = np.concatenate([a] + reps, 0)[:H + B]
    if T > 0:
        top = a[1:T + 1][::-1]
        a = np.concatenate([top, a], 0)
    if L > 0 or R > 0:
        a = cv2.copyMakeBorder(a, 0, 0, L, R, cv2.BORDER_REFLECT_101)
    Hn, Wn = a.shape[:2]
    inside = np.zeros((Hn, Wn), np.uint8)
    inside[T:T + H, L:L + W] = 1
    dist = cv2.distanceTransform(1 - inside, cv2.DIST_L2, 5)
    blur = cv2.GaussianBlur(a, (0, 0), max(Wn, Hn) * 0.012)
    wb = np.clip(dist / (max(Wn, Hn) * 0.05), 0, 1)[..., None]
    out = a * (1 - wb) + blur * wb
    out *= 1 - 0.18 * np.clip(dist / (max(Wn, Hn) * 0.12), 0, 1)[..., None]
    hf = img - cv2.GaussianBlur(img, (0, 0), 1.5)
    sd = hf[b == 0].std(0) if (b == 0).any() else np.full(3, 2.0)
    g = np.random.default_rng(seed).normal(0, 1, (Hn, Wn, 1)).astype(np.float32) * sd.mean()
    out += g * (dist > 0)[..., None]
    out[T:T + H, L:L + W] = img
    bn = np.zeros((Hn, Wn), b.dtype)
    bn[T:T + H, L:L + W] = b
    return out, bn


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--master", required=True)
    ap.add_argument("--sablon", required=True)
    ap.add_argument("--cikti", required=True)
    # varsayılanlar: şablonun uretim.ai.hazirla bloğu, yoksa aşağıdakiler; komut satırı ikisini de ezer
    ap.add_argument("--pay", type=float, default=None, help="ürün yüksekliği / (taban − ust) [0.88]")
    ap.add_argument("--yansima", type=float, default=None, help="yansıma kalan şiddeti, temas noktasında (1 = dokunma) [0.30]")
    ap.add_argument("--bulanik", type=float, default=None, help="yansıma bulanıklığı (ürün genişliği oranı, 0 = yok) [0.05]")
    ap.add_argument("--taban-y", type=int, default=None, help="master'da temas çizgisi (otomatik bulunamazsa)")
    ap.add_argument("--renk-kalan", type=float, default=None,
                    help="üründeki mavi ışık renginin kalan oranı (1 = dokunma) [0.3]")
    ap.add_argument("--data", default=None, help="iş verisi (is.json): metin katmanı (nefes payı) ve isteğe bağlı 'yerlesim' ayarı")
    ap.add_argument("--isilti", type=int, default=5, help="ışıltı noktası sayısı (ana taş + omuz taşları)")
    ap.add_argument("--isilti-elle", default=None,
                    help="'x,y,çap;...' dekupe pikselinde (ilk = ana taş); _isilti_kontrol.jpg'ye bakılarak verilir")
    ap.add_argument("--renkli-tas", default=None,
                    help="'x,y,yarıçap;...' dekupe pikselinde: rengi korunacak renkli taş (safir vb.); "
                         "is.json 'renkli_tas' ile de verilir")
    a = ap.parse_args()
    T = json.loads(Path(a.sablon).read_text(encoding="utf-8"))
    U = T["uretim"]
    hz = {"pay": 0.88, "yansima": 0.30, "bulanik": 0.05, "renk_kalan": 0.3, **U.get("ai", {}).get("hazirla", {})}
    for k in ("pay", "yansima", "bulanik", "renk_kalan"):
        if getattr(a, k) is None:
            setattr(a, k, hz[k])
    out = Path(a.cikti)
    out.mkdir(parents=True, exist_ok=True)
    master = Image.open(a.master).convert("RGB")
    m = maske(master, out / "_alfa.png")
    kb = U.get("ai", {}).get("hazirla", {}).get("kaide_lab_b")
    if kb is not None:
        m, ko = kaide_ayir(np.asarray(master), m, float(kb))
        if ko > 0.001:
            print(f"kaide ürün maskesinden ayrıldı: %{ko * 100:.1f}", file=sys.stderr)
    K = urun_kutusu(m, a.taban_y)
    rx0, rx1, ry0, rt = K["x0"], K["x1"], K["y0"], K["taban"]
    rw, rh = rx1 - rx0 + 1, rt - ry0 + 1
    rcx = (rx0 + rx1) / 2
    img = np.asarray(master).astype(np.float32)
    temiz, oran = bosluk_temizle(np.asarray(master), K["maske"].astype(np.uint8), (rx0, ry0, rw, rh))
    if oran > 0.001:
        K["maske"] = temiz > 0
        print(f"ürün maskesinden iç boşluk (zemin) çıkarıldı: %{oran * 100:.1f}", file=sys.stderr)
    renk = None
    renkli = a.renkli_tas or (json.loads(Path(a.data).read_text(encoding="utf-8")).get("renkli_tas") if a.data else None)
    if a.renk_kalan < 0.999:
        ek = renkli_tas_maskesi(K["maske"].shape, renkli, rx0, ry0) if renkli else None
        img, renk = renk_duzelt(img, K["maske"], rw, a.renk_kalan, ek)
        if renkli:
            renk["renkli_tas"] = renkli
        print(f"ürün rengi nötrlendi: LAB b {renk['once_b']} -> {renk['sonra_b']} (packshot ≈ -1)"
              + (f"; renkli taş korundu: {renkli}" if renkli else ""), file=sys.stderr)
    img = yansima_kis(img, K["maske"], rt, rw, a.yansima, a.bulanik, rh)
    # ışıltı: ürün dekupesi (temas çizgisine kadar) üzerinde
    cut = Image.fromarray(np.asarray(master)[ry0:rt + 1, rx0:rx1 + 1]).convert("RGBA")
    cut.putalpha(Image.fromarray(np.asarray(m)[ry0:rt + 1, rx0:rx1 + 1]))
    if a.isilti_elle:  # "x,y,cap;x,y,cap" dekupe pikselinde, ilk nokta ana taş
        gl = []
        for p in a.isilti_elle.split(";"):
            x, y, c = (float(v) for v in p.split(","))
            gl.append((round(x / rw, 4), round(y / rh, 4), c * (2.4 if not gl else 5.5), c))
    else:
        gl = tas_isiltilari(cut, a.isilti)
    isilti_kontrol(cut, gl, out / "_isilti_kontrol.jpg")
    Mw, Mh = master.size
    meta = {"master": str(Path(a.master).resolve()), "urun_master": [rx0, ry0, rw, rh], "pay": a.pay,
            "yansima": a.yansima, "renk": renk, "formatlar": {}}
    bm = K["maske"][ry0:rt + 1]
    plan, yer = {}, {}
    data = json.loads(Path(a.data).read_text(encoding="utf-8")) if a.data else {}
    nefes = int(U.get("nefes_payi_px", 48))
    pm = (K["maske"][ry0:rt + 1, rx0:rx1 + 1] > 0).astype(np.uint8) * 255
    for fmt in FORMATS:
        W, H = CANVAS[fmt]
        dy = U.get("kaydir", {}).get(fmt, 0)
        al = U["urun_alani"][fmt]
        taban, ust, cx = al["taban"] + dy, al["ust"] + dy, al["cx"]
        s = min(a.pay * (taban - ust) / rh, al["max_w"] / rw)  # hedef: şablonun ürün alanı kuralı
        ay = ayar_al(data, fmt)
        hedef = (s * ay.get("olcek", 1.0), cx + ay.get("dx", 0), taban + ay.get("dy", 0))
        # nefes payı + güvenli alan: işin gerçek metin katmanına göre; yalnız ürünün boyu/konumu değişir
        layer, ink, slotlar = sabit_katman(T, fmt, data, Path(a.sablon).parent)
        alan = guvenli_alan(U, fmt)
        yasak = yasak_bolge(ink, nefes, alan)
        s, cx, taban, durum = coz(pm, rcx - rx0, hedef, yasak, fmt, yatay_serbest=bool(ay.get("yatay_serbest")))
        yer[fmt] = dict(layer=layer, ink=ink, slotlar=slotlar, alan=alan, yasak=yasak, durum=durum,
                        hedef=hedef, s=s, cx=cx, taban=taban)
        plan[fmt] = (s, rcx - cx / s, rt - taban / s, W / s, H / s, cx, taban)
    # kırpımlar master dışına taşıyorsa zemin yerelde genişletilir (ürün aynı kalır)
    L = max(0, -min(p[1] for p in plan.values()))
    T_ = max(0, -min(p[2] for p in plan.values()))
    R = max(0, max(p[1] + p[3] for p in plan.values()) - Mw)
    B = max(0, max(p[2] + p[4] for p in plan.values()) - Mh)
    L, T_, R, B = (int(np.ceil(v * 1.03 + 4)) if v > 0 else 0 for v in (L, T_, R, B))
    if L or T_ or R or B:
        ys_all = np.nonzero(K["maske"].any(1))[0]
        # alt uzatma kaynağı yansımanın tamamen bittiği yerden başlar (ISNet yansımayı eksik alabilir:
        # aynalanmış ürün boyu da hesaba katılır), yoksa yansımanın ucu aynalanıp alta hayalet olarak düşer
        bant = min(Mh - 64, int(max(ys_all.max(), rt + rh * 1.08) + Mh * 0.03))
        img, _ = genislet(img, K["maske"].astype(np.uint8), L, T_, R, B, bant)
        meta["genisletme"] = {"sol": L, "ust": T_, "sag": R, "alt": B, "alt_bant_y": bant}
        print(f"master genişletildi: sol {L}, üst {T_}, sağ {R}, alt {B}", file=sys.stderr)
    src = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    src.save(out / "_master_hazir.png")
    kontrol = []
    for fmt, (s, left, top, cw, ch, cx, taban) in plan.items():
        W, H = CANVAS[fmt]
        left, top = left + L, top + T_
        if cw < W * 0.98:
            print(f"uyarı {fmt}: büyütme {W / cw:.2f}x", file=sys.stderr)
        box = (left, top, left + cw, top + ch)  # alt-piksel hassas kırpım + yeniden örnekleme (1x ve video için 2x)
        name, name2 = f"sahne_{fmt}.png", f"sahne_{fmt}@2x.png"
        src.resize((W, H), Image.LANCZOS, box=box).save(out / name)
        src.resize((2 * W, 2 * H), Image.LANCZOS, box=box).save(out / name2, compress_level=1)
        px, py = cx - (rcx - rx0) * s, taban - rh * s
        Y = yer[fmt]
        from yerlesim import _urun_maskesi
        P = _urun_maskesi(pm, s, cx, taban, rcx - rx0, W, H)
        bosluk = bosluk_raporu(P, Y["ink"], Y["slotlar"], Y["alan"])
        # ışıltı yıldızı sabit öğelere taşmasın: yarı boyu, merkezin metin/rozet/logoya uzaklığını geçmez
        d_ink = cv2.distanceTransform((~Y["ink"]).astype(np.uint8), cv2.DIST_L2, 5)
        isilti = []
        for fx, fy, sz, c in gl:
            gx, gy = int(np.clip(px + fx * rw * s, 0, W - 1)), int(np.clip(py + fy * rh * s, 0, H - 1))
            isilti.append([fx, fy, int(min(round(sz * s), max(8, 2 * (d_ink[gy, gx] - 6)))), round(c * s)])
        meta["formatlar"][fmt] = {
            "dosya": name, "dosya_2x": name2, "olcek": round(s, 4),
            "urun_kutusu": [round(px), round(py), round(rw * s), round(rh * s)],
            "isilti": isilti,  # [fx, fy, ışıltı boyu, taş çapı]
            "kirpim_master": [round(left - L), round(top - T_), round(cw), round(ch)],
            "yerlesim": {"durum": Y["durum"], "olcek_hedefe_gore": round(s / Y["hedef"][0], 3),
                         "kayma": [round(cx - Y["hedef"][1]), round(taban - Y["hedef"][2])],
                         "bosluk_px": bosluk, "nefes_payi_px": nefes, "guvenli_alan": list(Y["alan"]),
                         "uygun": all(v >= nefes for k, v in bosluk.items() if k != "guvenli_alan")
                         and bosluk["guvenli_alan"] >= 0,
                         "sabit_oge_uyari": sabit_oge_uyarilari(Y["ink"], Y["slotlar"], Y["alan"], fmt)}}
        yz = meta["formatlar"][fmt]["yerlesim"]
        for u in yz["sabit_oge_uyari"]:
            print("uyarı:", u, file=sys.stderr)
        kontrol.append(kontrol_gorseli(Image.open(out / name), Y["layer"], Y["yasak"], P, Y["alan"],
                                       f"{fmt} · {Y['durum']} · ölçek x{yz['olcek_hedefe_gore']} · kayma {yz['kayma']}\n"
                                       + " ".join(f"{k} {v}" for k, v in bosluk.items())
                                       + ("\n" + "; ".join(yz["sabit_oge_uyari"]) if yz["sabit_oge_uyari"] else "")))
    if kontrol:  # yerleşim kontrolü: kırmızı = nefes payı / güvenli alan dışı, yeşil = ürün kenarı, sarı = güvenli alan
        hh = 900
        ims = [k.resize((round(k.width * hh / k.height), hh), Image.LANCZOS) for k in kontrol]
        sheet = Image.new("RGB", (sum(i.width for i in ims) + 10 * (len(ims) - 1), hh), "white")
        x = 0
        for i in ims:
            sheet.paste(i, (x, 0)); x += i.width + 10
        sheet.save(out / "_yerlesim_kontrol.jpg", quality=88)
    (out / "sahne.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(meta["formatlar"], ensure_ascii=False))


if __name__ == "__main__":
    main()
