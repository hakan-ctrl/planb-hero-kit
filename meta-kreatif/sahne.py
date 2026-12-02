"""Ürün sahnesi: zemin (yerel prosedürel veya AI plakası) + gerçek ürün dekupesi + yansıma + gölge + ışıltı.

Ürün pikselleri hiçbir aşamada AI'dan geçmez: dekupe birebir yerleşir, yalnızca altına yansıma/gölge eklenir.
Ürün alanı şablondaki scene.product_zone'dan gelir; ürün bu alanın dışına taşmaz.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from render import CANVAS


def _hex(c):
    c = c.lstrip("#")
    return np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)], np.float32)


class ZeminUretici:
    """Lacivert stüdyo zemini: merkez spot + çapraz yumuşak ışık süpürmesi + alt yansıtıcı yüzey + gren.
    Statik ve video kareleri aynı tabandan üretilir; videoda yalnızca ışık süpürmesi kayar."""

    def __init__(self, fmt: str, base="#002856", seed=7):
        W, H = CANVAS[fmt]
        self.W, self.H = W, H
        y, x = np.mgrid[0:H, 0:W].astype(np.float32)
        nx, ny = (x - W / 2) / W, (y - H * 0.52) / H
        r = np.sqrt(nx ** 2 * 1.4 + ny ** 2)
        b = _hex(base)
        dark, light = b * 0.10, np.minimum(b * 1.55 + 18, 255)
        t = np.clip(1 - r / 0.75, 0, 1) ** 1.6
        self.taban = dark[None, None] + (light - dark)[None, None] * t[..., None]
        ang = math.radians(-28)
        self.cos = math.cos(ang)
        self.d0 = (x - W * 0.62) * math.cos(ang) + (y - H * 0.30) * math.sin(ang)
        self.sweep_env = np.clip(1 - np.abs(ny) * 1.6, 0, 1) * 0.22
        floor = 1 / (1 + np.exp(-(y - H * 0.70) / (H * 0.035)))
        self.floor = (1 - 0.35 * floor)[..., None]
        self.gren = np.random.default_rng(seed).normal(0, 1.6, self.taban.shape).astype(np.float32)
        self.isik = np.array([120, 150, 205], np.float32)

    def kare(self, kayma=0.0) -> Image.Image:
        """kayma: ışık süpürmesinin genişliğe oranla yatay kayması (0 = statik konum)."""
        d = self.d0 - kayma * self.W * self.cos
        sweep = np.exp(-(d / (self.W * 0.10)) ** 2) * self.sweep_env
        img = (self.taban + self.isik * sweep[..., None]) * self.floor + self.gren
        return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB").convert("RGBA")


def prosedurel_zemin(fmt: str, base="#002856", seed=7) -> Image.Image:
    return ZeminUretici(fmt, base, seed).kare(0.0)


def _reflection(cut: Image.Image, strength=0.30, length=0.55, blur=2.5) -> Image.Image:
    ref = cut.transpose(Image.FLIP_TOP_BOTTOM)
    w, h = ref.size
    grad = np.clip(1 - np.linspace(0, 1, h) / length, 0, 1) ** 1.8 * strength
    a = np.asarray(ref.getchannel("A")).astype(np.float32) * grad[:, None]
    ref.putalpha(Image.fromarray(a.astype(np.uint8)))
    return ref.filter(ImageFilter.GaussianBlur(blur))


def _glint(size: int, alpha=230) -> Image.Image:
    """4 kollu ince yıldız ışıltısı."""
    s = size * 4
    im = Image.new("L", (s, s), 0)
    d = ImageDraw.Draw(im)
    c = s // 2
    for (dx, dy, main) in ((1, 0, True), (0, 1, True), (0.7, 0.7, False), (0.7, -0.7, False)):
        L = c * (0.98 if main else 0.42)
        # kollar uca doğru incelir: merkezde kalın, uçta ince çizgiler üst üste
        for wfac, lfac in ((7, 0.35), (4, 0.65), (2, 1.0)):
            ll = L * lfac
            d.line([(c - dx * ll, c - dy * ll), (c + dx * ll, c + dy * ll)], fill=255,
                   width=max(1, int(wfac * (1 if main else 0.6) * s / 160)))
    im = im.filter(ImageFilter.GaussianBlur(max(1.2, s / 110)))
    core = Image.new("L", (s, s), 0)
    rr = s * 0.07
    ImageDraw.Draw(core).ellipse([c - rr, c - rr, c + rr, c + rr], fill=255)
    halo = Image.new("L", (s, s), 0)
    ImageDraw.Draw(halo).ellipse([c - rr * 3, c - rr * 3, c + rr * 3, c + rr * 3], fill=90)
    im = Image.fromarray(np.maximum.reduce([np.asarray(im), np.asarray(core.filter(ImageFilter.GaussianBlur(rr * 0.6))),
                                            np.asarray(halo.filter(ImageFilter.GaussianBlur(rr * 1.5)))]))
    im = im.resize((size, size), Image.LANCZOS)
    out = Image.new("RGBA", (size, size), (255, 255, 255, 0))
    out.putalpha(im.point(lambda v: v * alpha // 255))
    return out


def yildiz_isilti(size: int) -> np.ndarray:
    """Pırlanta üstü yıldız ışıltısı (alfa 0–1, size×size). Parlak taşın üstünde de seçilsin diye: keskin parlak
    çekirdek, uca doğru incelen ve sönen 4 ana ışın (taşın dışına taşar), kısa çapraz ışınlar, yumuşak hale.
    4x süper örnekleme ile çizilir."""
    import cv2
    s = max(16, size * 4)
    c = (s - 1) / 2
    ray = np.zeros((s, s), np.float32)
    yy, xx = np.mgrid[0:s, 0:s].astype(np.float32)
    dx, dy = xx - c, yy - c
    r = np.hypot(dx, dy)
    for ang, L, w0 in ((0, 0.5, 0.030), (90, 0.5, 0.030), (45, 0.24, 0.018), (135, 0.24, 0.018)):
        t = np.deg2rad(ang)
        u = np.abs(dx * np.cos(t) + dy * np.sin(t))       # ışın boyunca
        v = np.abs(-dx * np.sin(t) + dy * np.cos(t))      # ışına dik
        Lp = L * s
        wid = np.maximum(w0 * s * (1 - u / Lp), 0.6)      # uca doğru incelir
        a = np.clip(1 - v / wid, 0, 1) * np.clip(1 - u / Lp, 0, 1) ** 1.4
        ray = np.maximum(ray, a)
    core = np.exp(-(r / (s * 0.028)) ** 2)
    halo = 0.40 * np.exp(-(r / (s * 0.10)) ** 2)
    al = np.maximum.reduce([ray, core, halo])
    al = cv2.GaussianBlur(al, (0, 0), 1.6)
    al = cv2.resize(al, (size, size), interpolation=cv2.INTER_AREA)
    return np.clip(al / max(al.max(), 1e-6), 0, 1)


def yerlestir(zemin: Image.Image, cut: Image.Image, zone, width_ratio=0.66, max_h_ratio=0.62,
              glints=(), glint_scale=1.0, shadow=True, glint_alphas=None, zoom=1.0,
              reflection=0.30, shadow_strength=150) -> tuple[Image.Image, dict]:
    """Dekupeyi ürün alanına yerleştirir. zone=[x,y,w,h]; ürün + yansıma alanın içinde kalır.
    glints: dekupe koordinatlarında (oran) ışıltı noktaları [(fx, fy, boyut_px)]."""
    zx, zy, zw, zh = zone
    k = min(zw * width_ratio / cut.width, zh * max_h_ratio / cut.height) * zoom
    pw, ph = round(cut.width * k), round(cut.height * k)
    prod = cut.resize((pw, ph), Image.LANCZOS)
    px = zx + (zw - pw) // 2
    refl_h = round(ph * 0.45) if reflection > 0 else round(ph * 0.08)
    py = zy + (zh - ph - refl_h) // 2 + round(ph * 0.05)
    canvas = zemin.copy()
    if shadow:
        sh = Image.new("L", canvas.size, 0)
        ImageDraw.Draw(sh).ellipse([px + pw * 0.12, py + ph * 0.90, px + pw * 0.88, py + ph * 1.06], fill=shadow_strength)
        sh = sh.filter(ImageFilter.GaussianBlur(ph * 0.06))
        dark = Image.new("RGBA", canvas.size, (0, 4, 14, 0))
        dark.putalpha(sh)
        canvas.alpha_composite(dark)
    if reflection > 0:
        refl = _reflection(prod, strength=reflection)
        canvas.alpha_composite(refl.crop((0, 0, pw, refl_h)), (px, py + ph - round(ph * 0.02)))
    canvas.alpha_composite(prod, (px, py))
    for i, (fx, fy, s) in enumerate(glints):
        a = 230 if glint_alphas is None else int(230 * glint_alphas[i])
        if a <= 4:
            continue
        g = _glint(round(s * k * glint_scale), alpha=a)
        canvas.alpha_composite(g, (round(px + fx * pw - g.width / 2), round(py + fy * ph - g.height / 2)))
    info = {"urun_kutusu": [px, py, pw, ph], "olcek": round(k, 3), "yansima_alt": py + ph + refl_h}
    if py < zy or py + ph + refl_h > zy + zh + 2:
        raise ValueError(f"Ürün alanı taşıyor: {info} zone={zone}")
    return canvas, info


def plaka_hazirla(plaka: Image.Image, fmt: str, odak_y: float = 0.5) -> Image.Image:
    """Tek AI plakasını (örn. 9:16 2K) hedef formata kırpar ve ölçekler. odak_y: kırpma merkezinin dikey oranı."""
    W, H = CANVAS[fmt]
    pw, ph = plaka.size
    hedef = W / H
    if pw / ph > hedef:
        cw, ch = round(ph * hedef), ph
    else:
        cw, ch = pw, round(pw / hedef)
    if cw < W or ch < H:
        raise ValueError(f"Plaka çözünürlüğü yetersiz: kırpım {cw}x{ch} < hedef {W}x{H}")
    x0 = (pw - cw) // 2
    y0 = min(max(round(ph * odak_y - ch / 2), 0), ph - ch)
    return plaka.crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.LANCZOS).convert("RGBA")


class PlakaVideo:
    """AI plakasından video zemini: yavaş yaklaşma + ZeminUretici ile aynı kayan ışık süpürmesi (ekran karışımı).

    Titreşimsiz yaklaşma: her kare, yüksek çözünürlüklü kaynaktan (verilmezse plakanın 2x büyütmesi) alt-piksel
    hassas afin dönüşümle üretilir ve kutu filtresiyle (INTER_AREA) indirgenir. Tam sayıya yuvarlanan kırpım
    (kare kare 1 px sıçrayan ölçek/konum) ve her karede yeniden LANCZOS örnekleme ince detayda titreme yapıyordu.
    Işıltılar da kaynak üzerinde, dönüşümden önce çizilir: görüntüyle birlikte pürüzsüz ölçeklenir."""

    def __init__(self, plaka_fmt: Image.Image, fmt: str, isik_gucu: float = 0.55, kaynak: Image.Image | None = None):
        import cv2
        self.cv2 = cv2
        self.plaka = plaka_fmt.convert("RGB")
        self.zu = ZeminUretici(fmt)
        self.W, self.H = self.plaka.size
        self.isik_gucu = isik_gucu
        if kaynak is None:
            kaynak = self.plaka.resize((self.W * 2, self.H * 2), Image.LANCZOS)
        self.src = np.ascontiguousarray(np.asarray(kaynak.convert("RGB")))
        self.f = self.src.shape[1] / self.W
        self._sprite = {}

    def _isilti(self, size: int):
        if size not in self._sprite:
            g = np.asarray(_glint(size, alpha=255)).astype(np.float32)
            self._sprite[size] = (g[..., 3] / 255.0)
        return self._sprite[size]

    def kare(self, kayma: float, zoom: float, isiltilar=()) -> Image.Image:
        """isiltilar: [(x, y, boyut_px, guc)] plaka (1x, yaklaşmasız) koordinatında; guc 0–1."""
        cv2, W, H, f = self.cv2, self.W, self.H, self.f
        src = self.src
        if isiltilar:
            src = src.astype(np.float32)
            Hs, Ws = src.shape[:2]
            for x, y, size, g in isiltilar:
                if g < 0.01:
                    continue
                al = self._isilti(max(4, round(size * f))) * g
                s = al.shape[0]
                x0, y0 = round(x * f - s / 2), round(y * f - s / 2)
                xa, ya, xb, yb = max(0, x0), max(0, y0), min(Ws, x0 + s), min(Hs, y0 + s)
                if xa >= xb or ya >= yb:
                    continue
                a = al[ya - y0:yb - y0, xa - x0:xb - x0, None]
                src[ya:yb, xa:xb] = src[ya:yb, xa:xb] * (1 - a) + 255 * a
            src = np.clip(src, 0, 255).astype(np.uint8)
        Hs, Ws = src.shape[:2]
        if abs(zoom - 1.0) > 1e-6:
            M = np.float32([[zoom, 0, (1 - zoom) * Ws / 2], [0, zoom, (1 - zoom) * Hs / 2]])
            big = cv2.warpAffine(src, M, (Ws, Hs), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        else:
            big = src
        a = cv2.resize(big, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32)
        d = self.zu.d0 - kayma * W * self.zu.cos
        sweep = np.exp(-(d / (W * 0.10)) ** 2) * self.zu.sweep_env * self.isik_gucu
        isik = self.zu.isik[None, None] * sweep[..., None]
        out = 255 - (255 - a) * (255 - isik) / 255  # ekran (screen) karışımı
        return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB").convert("RGBA")


def otomatik_isilti(cut: Image.Image, n=3):
    """Dekupede pırlanta ışıltı noktaları: parlaklık × yerel kontrast (fasetli taş) tepe noktaları.
    Dönüş: [(fx, fy, boyut_px_dekupe)] — ilk nokta ana taş (büyük), diğerleri küçük."""
    import cv2
    a = np.asarray(cut.convert("RGBA")).astype(np.float32)
    al = a[..., 3] / 255
    mx, mn = a[..., :3].max(2), a[..., :3].min(2)
    sat = (mx - mn) / np.maximum(mx, 1)
    L = (a[..., :3] @ np.array([0.299, 0.587, 0.114], np.float32)) * (al > 0.9) * (1 - np.clip(sat * 3, 0, 1))
    w = max(5, int(cut.width * 0.025) | 1)
    mu = cv2.blur(L, (w, w))
    sd = np.sqrt(np.clip(cv2.blur(L * L, (w, w)) - mu * mu, 0, None))
    inside = cv2.erode((al > 0.9).astype(np.uint8), np.ones((2 * w + 1, 2 * w + 1), np.uint8)).astype(np.float32)
    # çevresi de parlak olan noktalar (taş yuvası) metal kenar parlamasından ayrılır: geniş pencerede ortalama
    wide = cv2.blur(L, (4 * w + 1, 4 * w + 1)) / 255
    hot = cv2.blur((L > 242).astype(np.float32), (w, w))  # fasetli taş: çok parlak piksel yoğunluğu + kontrast
    score = cv2.GaussianBlur(sd * hot * inside * wide, (0, 0), w / 2)
    pts, sep = [], cut.width * 0.14
    s = score.copy()
    for _ in range(n + 1):
        y, x = np.unravel_index(int(np.argmax(s)), s.shape)
        if s[y, x] <= 0:
            break
        pts.append((round(x / cut.width, 3), round(y / cut.height, 3)))
        yy, xx = np.ogrid[:s.shape[0], :s.shape[1]]
        s[(yy - y) ** 2 + (xx - x) ** 2 < sep ** 2] = 0
    # ana taş: yüzük/kolye packshot'larında yatayda ortadaki aday (tektaş, solitaire)
    if pts:
        main = min(range(len(pts)), key=lambda i: abs(pts[i][0] - 0.5))
        pts = [pts[main]] + [q for i, q in enumerate(pts) if i != main]
    sizes = [0.20] + [0.07] * (len(pts) - 1)
    return [(float(fx), float(fy), round(cut.width * k)) for (fx, fy), k in list(zip(pts, sizes))[:n]]


def yerlestir_kutu(zemin: Image.Image, cut: Image.Image, alan: dict, kacin=(), glints=(), glint_alphas=None,
                   shadow_strength=170) -> tuple[Image.Image, dict]:
    """Şablonun ürün alanına yerleştirme (dik veya yatay her görünüm için):
    alan = {cx, taban, max_w, max_h, ust}: ürün max_w × max_h içine sığar, alt kenarı tabana oturur, cx'e ortalanır,
    üst kenarı 'ust'un altında kalır. kacin = [(cx, cy, r)] daireler (ör. rozet): çakışırsa ürün %3 adımlarla küçülür."""
    k = min(alan["max_w"] / cut.width, alan["max_h"] / cut.height, (alan["taban"] - alan["ust"]) / cut.height)
    am = np.asarray(cut.getchannel("A")) > 40
    while True:
        pw, ph = round(cut.width * k), round(cut.height * k)
        px, py = round(alan["cx"] - pw / 2), alan["taban"] - ph
        hit = False
        for ccx, ccy, r in kacin:
            ys, xs = np.nonzero(am)
            X = px + xs * pw / cut.width
            Y = py + ys * ph / cut.height
            if ((X - ccx) ** 2 + (Y - ccy) ** 2 < r * r).any():
                hit = True
                break
        if not hit or k < 0.05:
            break
        k *= 0.97
    prod = cut.resize((pw, ph), Image.LANCZOS)
    canvas = zemin.convert("RGBA").copy()
    sh = Image.new("L", canvas.size, 0)
    ImageDraw.Draw(sh).ellipse([px + pw * 0.15, py + ph * 0.93, px + pw * 0.85, py + ph * 1.04], fill=shadow_strength)
    sh = sh.filter(ImageFilter.GaussianBlur(max(4, min(pw, ph) * 0.05)))
    dark = Image.new("RGBA", canvas.size, (0, 4, 14, 0))
    dark.putalpha(sh)
    canvas.alpha_composite(dark)
    canvas.alpha_composite(prod, (px, py))
    for i, (fx, fy, s) in enumerate(glints):
        a = 230 if glint_alphas is None else int(230 * glint_alphas[i])
        if a <= 4:
            continue
        g = _glint(max(4, round(s * k)), alpha=a)
        canvas.alpha_composite(g, (round(px + fx * pw - g.width / 2), round(py + fy * ph - g.height / 2)))
    return canvas, {"urun_kutusu": [px, py, pw, ph], "olcek": round(k, 3)}
