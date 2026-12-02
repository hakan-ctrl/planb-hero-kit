"""Zen Diamond Friday ikon taslakları — 'son 30 günün en düşük fiyatı' rozetinin tam karşısına (aynalı konum, aynı boyut) konur.
716x716 RGBA çizilir (rozet ile aynı çözünürlük).  python df_ikon.py <cikti_dir>"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

K = Path(__file__).parent
F_B = str(K / "fonts/ZonaPro-Bold.otf"); F_R = str(K / "fonts/ZonaPro-Regular-TR.ttf"); F_L = str(K / "fonts/ZonaPro-Light.otf")
KIR = (193, 2, 48, 255); KOYU = (122, 0, 30, 255); BEY = (255, 255, 255, 255)
N = 716


def ortala(dr, cy, t, font, fill, iz=0):
    w = sum(font.getlength(c) for c in t) + iz * (len(t) - 1)
    x = (N - w) / 2
    for i, ch in enumerate(t):
        dr.text((x, cy), ch, font=font, fill=fill, anchor="lm")
        x += font.getlength(ch) + iz
    return w


def elmas(dr, cx, cy, w, fill, cizgi=None, lw=3):
    h = w * 0.82; tac = h * 0.32; tabla = w * 0.55
    u = cy - h / 2; k = u + tac; a = cy + h / 2
    dr.polygon([(cx - tabla / 2, u), (cx + tabla / 2, u), (cx + w / 2, k), (cx, a), (cx - w / 2, k)], fill=fill)
    if cizgi:
        for p, q in (((cx - w / 2, k), (cx + w / 2, k)), ((cx - tabla / 2, u), (cx - w * .14, k)), ((cx + tabla / 2, u), (cx + w * .14, k)),
                     ((cx - w * .14, k), (cx, u)), ((cx + w * .14, k), (cx, u)), ((cx - w * .14, k), (cx, a)), ((cx + w * .14, k), (cx, a))):
            dr.line([p, q], fill=cizgi, width=lw)


def i1_beyaz_muhur():
    """rozetin aynı dalgalı şekli, beyaz: rozet ile çift oluşturur, renk tersine döner"""
    r = np.asarray(Image.open(K / "firsat/rozet_son30.png").convert("RGBA")).astype(np.float32)
    rgb = r[..., :3]; al = r[..., 3:4]
    # kırmızı → beyaz, koyu halka → açık pembe
    koyu = (rgb[..., 0:1] < 150).astype(np.float32)
    yeni = BEY[:3] * (1 - koyu) + np.array([240, 205, 214]) * koyu
    im = Image.fromarray(np.concatenate([yeni, al], 2).clip(0, 255).astype(np.uint8))
    # eski yazıyı sil: iç alanı beyazla doldur
    dr = ImageDraw.Draw(im)
    dr.ellipse([140, 140, N - 140, N - 140], fill=BEY)
    elmas(dr, N / 2, 205, 120, KIR, cizgi=(255, 170, 190, 255), lw=4)
    ortala(dr, 345, "DIAMOND", ImageFont.truetype(F_B, 98), KIR, 2)
    ortala(dr, 448, "FRIDAY", ImageFont.truetype(F_R, 84), KIR, 14)
    return im


def i2_elmas():
    """kırmızı faset elmas: tacında DIAMOND, kuşakta FRIDAY"""
    im = Image.new("RGBA", (N, N), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
    w = 700; cx = N / 2; u = 70; tac = 230; a = 690; tabla = 420; kus = u + tac
    dr.polygon([(cx - tabla / 2, u), (cx + tabla / 2, u), (cx + w / 2, kus), (cx, a), (cx - w / 2, kus)], fill=KIR)
    c = (255, 120, 150, 255); lw = 4
    for p, q in (((cx - tabla / 2, u), (cx - 170, kus)), ((cx + tabla / 2, u), (cx + 170, kus)),
                 ((cx - 170, kus), (cx, a)), ((cx + 170, kus), (cx, a)), ((cx - w / 2, kus), (cx, a)), ((cx + w / 2, kus), (cx, a))):
        dr.line([p, q], fill=c, width=lw)
    dr.line([(cx - w / 2 + 10, kus), (cx + w / 2 - 10, kus)], fill=BEY, width=6)
    ortala(dr, u + tac / 2 + 8, "DIAMOND", ImageFont.truetype(F_B, 92), BEY, 2)
    ortala(dr, kus + 92, "FRIDAY", ImageFont.truetype(F_R, 72), BEY, 12)
    return im


def i3_daire():
    """kırmızı daire, ince beyaz iç halka, üstte beyaz elmas, iki satır"""
    im = Image.new("RGBA", (N, N), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
    dr.ellipse([8, 8, N - 8, N - 8], fill=KIR)
    dr.ellipse([40, 40, N - 40, N - 40], outline=BEY, width=6)
    elmas(dr, N / 2, 200, 120, BEY, cizgi=KIR, lw=4)
    ortala(dr, 350, "DIAMOND", ImageFont.truetype(F_B, 100), BEY, 2)
    f = ImageFont.truetype(F_L, 64); w = ortala(dr, 455, "FRIDAY", f, BEY, 16)
    y = 455; g = 46
    dr.line([((N - w) / 2 - 22 - g, y), ((N - w) / 2 - 22, y)], fill=BEY, width=5)
    dr.line([((N + w) / 2 + 6, y), ((N + w) / 2 + 6 + g, y)], fill=BEY, width=5)
    return im


VARYANT = {"1_beyaz_muhur": i1_beyaz_muhur, "2_elmas": i2_elmas, "3_daire": i3_daire}

if __name__ == "__main__":
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    for k, fn in VARYANT.items():
        fn().save(out / f"ikon_{k}.png"); print(k)
