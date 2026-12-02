"""DD Ekim 26 'SON XX GÜNÜN EN DÜŞÜK FİYATI' beyaz hap kutusu — finalden ölçülerek kodla çizilir (3x çözünürlük).
1:1 ölçüsü (dd1_1080): 715x52 px, köşe yarıçapı 7, alta yumuşak gölge; yazı Aviano Sans (SON XX GÜNÜN kalın +
EN DÜŞÜK FİYATI normal), #343432. 4:5 ×1.0755, 9:16 (reels) ×0.906.
  python hap_yap.py  ->  ../firsat/hap_son{90,30}_{fmt}.png (gölge payı dahil) + hap.json (kutu konumu)"""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "firsat"
FONTS = HERE.parent / "fonts"
K = 3
W1, H1, R1 = 715, 52, 7
OLCEK = {"1x1": 1.0, "4x5": 1.0755, "9x16": 0.906}
# 1:1 yazı (kalibre/dd1x1_kal.json): kalın 39 px, normal 40 px, baseline hap üstünden 39 px.
# Finaldeki kalın kısım Aviano Bold'dan kalın (gövde 0.128 em): 14/1000 em kontur ile kalınlaştırılır.
# Harf aralığı mürekkep genişliği hedefinden bulunur (1:1 final: kalın 317 px, normal 341 px, arası 19 px).
KALIN = ("AvianoSansBold.otf", 38, 322, 14)
INCE = ("AvianoSansRegular.otf", 39, 346, 0)
BASE = 39
ARA = 15          # kalın ve normal grup arası (mürekkep), 1:1
RENK = (52, 52, 50, 255)
GOLGE = 14        # gölge payı (her yanda, 1:1)


def ink(f, s, tr, st=0):
    x0 = x1 = None
    extra = 0.0
    for i, ch in enumerate(s):
        px = f.getlength(s[:i + 1]) - f.getlength(ch) + extra
        b = f.getbbox(ch, anchor="ls", stroke_width=st)
        if b[2] > b[0]:
            x0 = px + b[0] if x0 is None else min(x0, px + b[0])
            x1 = px + b[2] if x1 is None else max(x1, px + b[2])
        extra += tr
    return x0, x1


def yaz(d, s, f, tr, pen, base, st=0):
    extra = 0.0
    kw = {"stroke_width": st, "stroke_fill": RENK} if st else {}
    for i, ch in enumerate(s):
        d.text((pen + f.getlength(s[:i + 1]) - f.getlength(ch) + extra, base), ch, font=f, fill=RENK, anchor="ls", **kw)
        extra += tr


def aralik(f, s, hedef, st):
    """Mürekkep genişliği hedefe eşit olacak harf aralığı (90'lı metinden; 30'da aynısı kullanılır)."""
    a0, a1 = ink(f, s, 0, st)
    return (hedef - (a1 - a0) - 1) / max(1, len(s) - 1)


def hap(gun, k):
    s = K * k
    w, h, r, g = round(W1 * s), round(H1 * s), round(R1 * s), round(GOLGE * s)
    im = Image.new("RGBA", (w + 2 * g, h + 2 * g), (0, 0, 0, 0))
    sh = Image.new("L", im.size, 0)
    ImageDraw.Draw(sh).rounded_rectangle([g, g + round(4 * s), g + w, g + h + round(3 * s)], radius=r, fill=70)
    sh = sh.filter(ImageFilter.GaussianBlur(5 * s))
    gol = Image.new("RGBA", im.size, (90, 80, 30, 0))
    gol.putalpha(sh)
    im.alpha_composite(gol)
    ImageDraw.Draw(im).rounded_rectangle([g, g, g + w, g + h], radius=r, fill=(255, 255, 255, 255))
    fk = ImageFont.truetype(str(FONTS / KALIN[0]), round(KALIN[1] * s), layout_engine=ImageFont.Layout.RAQM)
    fi = ImageFont.truetype(str(FONTS / INCE[0]), round(INCE[1] * s), layout_engine=ImageFont.Layout.RAQM)
    sk, si = round(KALIN[3] * fk.size / 1000), round(INCE[3] * fi.size / 1000)
    tk = aralik(fk, "SON 90 GÜNÜN", KALIN[2] * s, sk)
    ti = aralik(fi, "EN DÜŞÜK FİYATI", INCE[2] * s, si)
    a, b = f"SON {gun} GÜNÜN", "EN DÜŞÜK FİYATI"
    ka0, ka1 = ink(fk, a, tk, sk)
    kb0, kb1 = ink(fi, b, ti, si)
    toplam = (ka1 - ka0) + ARA * s + (kb1 - kb0)
    x = g + w / 2 - toplam / 2
    d = ImageDraw.Draw(im)
    base = g + BASE * s
    yaz(d, a, fk, tk, x - ka0, base, sk)
    yaz(d, b, fi, ti, x + (ka1 - ka0) + ARA * s - kb0, base, si)
    return im.resize((round(im.width / K), round(im.height / K)), Image.LANCZOS)


def main():
    OUT.mkdir(exist_ok=True)
    meta = {}
    for fmt, k in OLCEK.items():
        for gun in (90, 30):
            hap(gun, k).save(OUT / f"hap_son{gun}_{fmt}.png")
        meta[fmt] = {"olcek": k, "golge_payi": round(GOLGE * k), "kutu": [round(W1 * k), round(H1 * k)]}
    (OUT / "hap.json").write_text(json.dumps(meta, indent=1))
    print(OUT)


if __name__ == "__main__":
    main()
