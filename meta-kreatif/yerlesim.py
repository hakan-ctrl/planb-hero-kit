"""Ürün yerleşimi: yalnız ürünün boyu ve konumu değişir, şablonun diğer öğeleri (başlık, rozet, kırmızı kutu, fiyat,
logo) yerinde kalır. (Sahip, 17 Eki 2026: "başka ürünlerde boyutlandırmayı değiştirmemiz gerekebilir. nefes payları
ve safezone kontrolleri yapalım.")

Kurallar:
- Nefes payı: ürün (maskesi, kutusu değil) her sabit öğeden en az `nefes_payi_px` (48 px) uzakta.
  Sabit öğeler o işin gerçek metin katmanından çıkarılır (ürün adı uzunluğu, fiyat genişliği işe göre değişir).
- Güvenli alan: ürün tamamen `guvenli_alan` dikdörtgeninde (9:16 Meta safe zone: üst 270, alt 672, yan 65).
- Hedef: şablonun ürün alanı kuralı (cx'e ortalı, tabana oturan, yükseklik = pay × (taban − ust), genişlik ≤ max_w).
  Hedef kurallara uyuyorsa aynen kullanılır. Uymuyorsa önce küçük kaydırma (önce dikey, sonra en çok ±40 px yatay),
  olmazsa %3 adımlarla küçültme.
- İşe özel ayar (is.json "yerlesim"): {"hepsi"|"4x5": {"olcek": 1.1, "dx": 0, "dy": -20}} — kurallar yine uygulanır.
"""
from __future__ import annotations

import numpy as np
import cv2
from PIL import Image, ImageDraw

from render import CANVAS, render


def guvenli_alan(U: dict, fmt: str) -> tuple[int, int, int, int]:
    W, H = CANVAS[fmt]
    # 9:16: Meta Reels/Story safe zone (üst 270, alt 672, yan 65). 1:1 ve 4:5 akışta resmi safe zone yok: kenardan 40 px.
    varsayilan = {"9x16": [65, 270, W - 65, H - 672]}.get(fmt, [40, 40, W - 40, H - 40])
    return tuple(U.get("guvenli_alan", {}).get(fmt, varsayilan))


def sabit_katman(T, fmt, data, base):
    """İşin gerçek metin/rozet/logo katmanı (alfa) ve slot bölgeleri."""
    layer, _ = render(T, fmt, data, {}, base, overlay=True)
    ink = np.asarray(layer.getchannel("A")) > 10
    slotlar = []
    for sl in T["formats"][fmt]["slots"]:
        if "box" in sl:
            ad = (sl.get("field") or sl["type"]).split("_")[0]
            slotlar.append((ad, tuple(sl["box"])))
    return layer, ink, slotlar


def yasak_bolge(ink: np.ndarray, nefes: int, alan) -> np.ndarray:
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * nefes + 1, 2 * nefes + 1))
    yasak = cv2.dilate(ink.astype(np.uint8), k).astype(bool)
    x0, y0, x1, y1 = alan
    disari = np.ones_like(yasak)
    disari[y0:y1, x0:x1] = False
    return yasak | disari


def _urun_maskesi(pm: np.ndarray, s, cx, taban, rcx_rel, W, H, q=1.0):
    rh = pm.shape[0]
    M = np.float32([[s * q, 0, (cx - rcx_rel * s) * q], [0, s * q, (taban - (rh - 1) * s) * q]])
    return cv2.warpAffine(pm, M, (int(W * q), int(H * q)), flags=cv2.INTER_NEAREST) > 0


def coz(pm: np.ndarray, rcx_rel: float, hedef: tuple, yasak: np.ndarray, fmt: str, yatay_serbest: bool = False):
    """pm: ürün maskesi (uint8 0/255, master kırpımı, alt kenar = temas çizgisi). hedef = (s0, cx0, taban0).
    Öncelik (onaylı görünüm korunur): 1) hedef konumda, ortada kalarak en çok %20 küçült; 2) dikey kaydır (±60 px);
    3) daha da küçült (en çok %75). Ürün başlık ve fiyatla aynı orta eksende kalır; yatay kaydırma yalnız işte
    istenirse (yerlesim: {"yatay_serbest": true} veya "dx").
    Dönüş: (s, cx, taban, durum) — durum: 'hedef' | 'kucultuldu' | 'kaydirildi' | 'kaydirildi_kucultuldu'."""
    W, H = CANVAS[fmt]
    s0, cx0, b0 = hedef

    def uygun(s, cx, b):
        return not (_urun_maskesi(pm, s, cx, b, rcx_rel, W, H) & yasak).any()

    olcekler = [s0 * (0.97 ** k) for k in range(0, 46)]
    sinir = next(i for i, v in enumerate(olcekler) if v < s0 * 0.80)
    for k, s in enumerate(olcekler[:sinir]):
        if uygun(s, cx0, b0):
            return s, cx0, b0, ("hedef" if k == 0 else "kucultuldu")
    dikey = sorted(range(-60, 61, 4), key=abs)
    yatay = sorted(range(-40, 41, 4), key=abs)
    for k, s in enumerate(olcekler):
        for dy in dikey:
            if uygun(s, cx0, b0 + dy):
                return s, cx0, b0 + dy, ("kaydirildi" if k == 0 else "kaydirildi_kucultuldu")
        for dx in (yatay[1:] if yatay_serbest else ()):
            for dy in dikey:
                if uygun(s, cx0 + dx, b0 + dy):
                    return s, cx0 + dx, b0 + dy, ("kaydirildi" if k == 0 else "kaydirildi_kucultuldu")
    raise ValueError(f"{fmt}: ürün nefes payı ve güvenli alan içine sığmıyor")


def bosluk_raporu(P: np.ndarray, ink: np.ndarray, slotlar, alan):
    dist = cv2.distanceTransform((~P).astype(np.uint8), cv2.DIST_L2, 5)
    rap = {}
    for ad, (x, y, w, h) in slotlar:
        reg = ink[y:y + h, x:x + w]
        if reg.any():
            rap[ad] = int(dist[y:y + h, x:x + w][reg].min())
    ys, xs = np.nonzero(P)
    x0, y0, x1, y1 = alan
    rap["guvenli_alan"] = int(min(xs.min() - x0, ys.min() - y0, x1 - 1 - xs.max(), y1 - 1 - ys.max()))
    return rap


def sabit_oge_uyarilari(ink: np.ndarray, slotlar, alan, fmt: str) -> list[str]:
    """Sabit öğeler yerinden oynamaz; yalnız raporlanır: 9:16'da Meta safe zone dışına taşan öğe (uzun ürün adı vb.)."""
    if fmt != "9x16":
        return []
    x0, y0, x1, y1 = alan
    out = []
    for ad, (x, y, w, h) in slotlar:
        ys, xs = np.nonzero(ink[y:y + h, x:x + w])
        if len(xs) and (xs.min() + x < x0 or xs.max() + x >= x1 or ys.min() + y < y0 or ys.max() + y >= y1):
            out.append(f"{ad} 9:16 safe zone dışına taşıyor")
    return out


def kontrol_gorseli(plaka: Image.Image, layer: Image.Image, yasak: np.ndarray, P: np.ndarray, alan, baslik: str):
    im = plaka.convert("RGBA").copy()
    im.alpha_composite(layer)
    a = np.asarray(im).astype(np.float32)
    r = yasak[..., None].astype(np.float32) * 0.28
    a[..., :3] = a[..., :3] * (1 - r) + np.array([255, 40, 40]) * r
    kenar = cv2.morphologyEx(P.astype(np.uint8), cv2.MORPH_GRADIENT, np.ones((5, 5), np.uint8)) > 0
    a[kenar, :3] = [40, 255, 120]
    out = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(out)
    d.rectangle(alan, outline=(255, 220, 0), width=3)
    try:
        from PIL import ImageFont
        f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 26)
    except OSError:
        f = None
    for i, satir in enumerate(baslik.split("\n")):
        d.text((14, 10 + 32 * i), satir, fill=(255, 255, 0), font=f, stroke_width=3, stroke_fill=(0, 0, 0))
    return out.convert("RGB")


def ayar_al(data: dict, fmt: str) -> dict:
    y = (data or {}).get("yerlesim", {})
    return {**y.get("hepsi", {}), **y.get(fmt, {})}
