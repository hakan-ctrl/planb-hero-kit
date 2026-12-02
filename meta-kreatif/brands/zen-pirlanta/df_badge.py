"""Zen Diamond Friday badge taslakları (4 varyant). Zona Pro + Zen kırmızısı #C10230, beyaz, bordo.
Çıktı: badge_<v>.png (şeffaf, 3x çizilip küçültülür) + kreatif üstü önizleme.
  python df_badge.py <cikti_dir>"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

K = Path(__file__).parent
F_B = str(K / "fonts/ZonaPro-Bold.otf")
F_SB = str(K / "fonts/ZonaPro-SemiBold.otf")
F_L = str(K / "fonts/ZonaPro-Light.otf")
F_T = str(K / "fonts/ZonaPro-Thin.otf")
KIR = (193, 2, 48, 255); BEY = (255, 255, 255, 255); BOR = (74, 9, 18, 255)
SS = 3  # süper örnekleme


def yazi(dr, xy, t, font, fill, iz=0, anchor="ls"):
    """harf aralıklı yazı; xy = sol taban çizgisi; genişliği döner"""
    x, y = xy
    for i, ch in enumerate(t):
        dr.text((x, y), ch, font=font, fill=fill, anchor=anchor)
        x += font.getlength(ch) + (iz if i < len(t) - 1 else 0)
    return x - xy[0]


def gen(t, font, iz):
    return sum(font.getlength(c) for c in t) + iz * (len(t) - 1)


def elmas(dr, cx, cy, w, fill, cizgi=None, lw=1):
    """faset çizgili yandan elmas ikonu"""
    h = w * 0.82; tac = h * 0.32
    ust_y = cy - h / 2; kus_y = ust_y + tac; alt_y = cy + h / 2
    tabla = w * 0.55
    poly = [(cx - tabla / 2, ust_y), (cx + tabla / 2, ust_y), (cx + w / 2, kus_y), (cx, alt_y), (cx - w / 2, kus_y)]
    dr.polygon(poly, fill=fill)
    if cizgi:
        dr.line([(cx - w / 2, kus_y), (cx + w / 2, kus_y)], fill=cizgi, width=lw)
        for a, b in (((cx - tabla / 2, ust_y), (cx - w * 0.14, kus_y)), ((cx + tabla / 2, ust_y), (cx + w * 0.14, kus_y)),
                     ((cx - w * 0.14, kus_y), (cx, ust_y)), ((cx + w * 0.14, kus_y), (cx, ust_y)),
                     ((cx - w * 0.14, kus_y), (cx, alt_y)), ((cx + w * 0.14, kus_y), (cx, alt_y))):
            dr.line([a, b], fill=cizgi, width=lw)


def kucult(im):
    return im.resize((im.width // SS, im.height // SS), Image.LANCZOS)


def v1_kurdele():
    """1-11 Kasım kurdelesinin aynısı: kırmızı bant, beyaz kalın yazı"""
    s = SS; f = ImageFont.truetype(F_B, 30 * s); iz = 1 * s; t = "DIAMOND FRIDAY"
    tw = gen(t, f, iz); ph = 18 * s; h = 50 * s; w = int(tw + 2 * ph)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
    dr.rectangle([0, 0, w, h], fill=KIR)
    yazi(dr, (ph, h / 2 + 11 * s), t, f, BEY, iz)
    return kucult(im)


def v2_ikili():
    """iki parça: beyaz DIAMOND (kırmızı yazı) + kırmızı FRIDAY (beyaz yazı), arada elmas"""
    s = SS; f = ImageFont.truetype(F_B, 30 * s); iz = 1 * s
    a, b = "DIAMOND", "FRIDAY"; ph = 16 * s; h = 50 * s
    wa = int(gen(a, f, iz) + 2 * ph + 22 * s); wb = int(gen(b, f, iz) + 2 * ph)
    im = Image.new("RGBA", (wa + wb, h), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
    dr.rectangle([0, 0, wa, h], fill=BEY); dr.rectangle([wa, 0, wa + wb, h], fill=KIR)
    elmas(dr, ph + 8 * s, h / 2, 17 * s, KIR)
    yazi(dr, (ph + 22 * s, h / 2 + 11 * s), a, f, KIR, iz)
    yazi(dr, (wa + ph, h / 2 + 11 * s), b, f, BEY, iz)
    return kucult(im)


def v3_cerceve():
    """zarif: ince beyaz çerçeve, harf aralıklı ince yazı, ortada kırmızı elmas"""
    s = SS; fa = ImageFont.truetype(F_SB, 25 * s); iz = 6 * s
    a, b = "DIAMOND", "FRIDAY"; ph = 22 * s; h = 48 * s; ara = 40 * s
    wa = gen(a, fa, iz); wb = gen(b, fa, iz); w = int(wa + wb + ara + 2 * ph)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
    lw = int(1.6 * s)
    dr.rectangle([lw // 2, lw // 2, w - lw // 2 - 1, h - lw // 2 - 1], outline=BEY, width=lw)
    y = h / 2 + 9 * s
    yazi(dr, (ph, y), a, fa, BEY, iz)
    elmas(dr, ph + wa + ara / 2, h / 2, 18 * s, KIR, cizgi=(255, 150, 170, 255), lw=max(1, s // 2))
    yazi(dr, (ph + wa + ara, y), b, fa, BEY, iz)
    return kucult(im)


def v4_muhur():
    """baget kesimli (köşeleri pahlı) kırmızı plaka, iki satır: DIAMOND kalın / FRIDAY ince, yanlarda çizgi; üstte elmas"""
    s = SS; fa = ImageFont.truetype(F_B, 34 * s); fb = ImageFont.truetype(F_L, 20 * s)
    a, b = "DIAMOND", "FRIDAY"; iza = 2 * s; izb = 9 * s
    wa = gen(a, fa, iza); wb = gen(b, fb, izb)
    w = int(wa + 2 * 28 * s); h = int(92 * s); p = 14 * s
    im = Image.new("RGBA", (w, h + 16 * s), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
    oy = 16 * s
    poly = [(p, oy), (w - p, oy), (w, oy + p), (w, oy + h - p), (w - p, oy + h), (p, oy + h), (0, oy + h - p), (0, oy + p)]
    dr.polygon(poly, fill=KIR)
    i = 5 * s
    ic = [(p + i * 0.6, oy + i), (w - p - i * 0.6, oy + i), (w - i, oy + p + i * 0.6), (w - i, oy + h - p - i * 0.6),
          (w - p - i * 0.6, oy + h - i), (p + i * 0.6, oy + h - i), (i, oy + h - p - i * 0.6), (i, oy + p + i * 0.6)]
    dr.polygon(ic, outline=(255, 255, 255, 150), width=max(1, s))
    # üstte elmas (çerçeveyi keser)
    dr.rectangle([w / 2 - 18 * s, oy - 2 * s, w / 2 + 18 * s, oy + 8 * s], fill=KIR)
    elmas(dr, w / 2, oy + 2 * s, 22 * s, BEY, cizgi=KIR, lw=max(1, s // 2))
    yazi(dr, ((w - wa) / 2, oy + 50 * s), a, fa, BEY, iza)
    by = oy + 77 * s
    yazi(dr, ((w - wb) / 2, by), b, fb, BEY, izb)
    cy = by - 7 * s; g = 26 * s
    dr.line([((w - wb) / 2 - 10 * s - g, cy), ((w - wb) / 2 - 10 * s, cy)], fill=BEY, width=max(1, s))
    dr.line([((w + wb) / 2 + 2 * s, cy), ((w + wb) / 2 + 2 * s + g, cy)], fill=BEY, width=max(1, s))
    return kucult(im)


VARYANT = {"1_kurdele": v1_kurdele, "2_ikili": v2_ikili, "3_cerceve": v3_cerceve, "4_muhur": v4_muhur}

if __name__ == "__main__":
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    for k, fn in VARYANT.items():
        b = fn(); b.save(out / f"badge_{k}.png"); print(k, b.size)
