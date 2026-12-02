"""Zen Ekim 26 'Son XX Günün En Düşük Fiyatı' rozeti — finalden ölçülerek vektörel yeniden çizim (4x çözünürlük).
Ölçüler 1:1 finaldeki (z7) 179 px rozetten: 16 dilimli kenar (r = 86 ± 4.5), kenardan 5–12.5 px içeride koyu
kırmızı dilimli bant, beyaz Zona Pro yazı (SON / XX GÜNÜN kalın / EN DÜŞÜK / FİYATI).
  python rozet_yap.py  ->  ../firsat/rozet_son90.png, rozet_son30.png (+ _rozet_kontrol.png)"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "firsat"
FONTS = HERE.parent / "fonts"
K = 4                      # çizim ölçeği (179 px -> 716 px)
BOX = 179
PARLAK, KOYU = (193, 2, 48, 255), (125, 2, 32, 255)
# satır: metin, font, boyut(1x), baseline (rozet kutusu üstünden, 1x), hedef mürekkep genişliği (1x)
SATIR = [("SON", "ZonaPro-Regular-TR.ttf", 22, 58.6, 46),
         ("{gun} GÜNÜN", "ZonaPro-Bold.otf", 23, 84.6, 116),
         ("EN DÜŞÜK", "ZonaPro-Regular-TR.ttf", 22, 111.4, 109),
         ("FİYATI", "ZonaPro-Regular-TR.ttf", 22, 136.6, 59)]


def dilimli(r0, amp, n=16, steps=2048):
    c = BOX * K / 2
    t = np.linspace(0, 2 * np.pi, steps, endpoint=False)
    r = (r0 + amp * np.cos(n * t)) * K
    return [(c + rr * np.cos(a), c + rr * np.sin(a)) for rr, a in zip(r, t)]


def ink_w(f, s, tr):
    x0 = x1 = None
    extra = 0.0
    for i, ch in enumerate(s):
        px = f.getlength(s[:i + 1]) - f.getlength(ch) + extra
        b = f.getbbox(ch, anchor="ls")
        if b[2] > b[0]:
            x0 = px + b[0] if x0 is None else min(x0, px + b[0])
            x1 = px + b[2] if x1 is None else max(x1, px + b[2])
        extra += tr
    return x0, x1


def tracking(s, fpath, size1x, hedef_w1x):
    f = ImageFont.truetype(str(FONTS / fpath), size1x * K, layout_engine=ImageFont.Layout.RAQM)
    x0, x1 = ink_w(f, s, 0)
    return (hedef_w1x * K - (x1 - x0)) / max(1, len(s) - 1)


def yaz(d, s, fpath, size1x, base1x, tr, cx):
    f = ImageFont.truetype(str(FONTS / fpath), size1x * K, layout_engine=ImageFont.Layout.RAQM)
    x0, x1 = ink_w(f, s, tr)
    pen = cx - (x0 + x1) / 2
    extra = 0.0
    for i, ch in enumerate(s):
        d.text((pen + f.getlength(s[:i + 1]) - f.getlength(ch) + extra, base1x * K), ch, font=f, fill="white", anchor="ls")
        extra += tr
    return round(tr / K, 2)


def rozet(gun: int) -> Image.Image:
    im = Image.new("RGBA", (BOX * K, BOX * K), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.polygon(dilimli(85.5, 4.5), fill=PARLAK)
    d.polygon(dilimli(85.5 - 5.0, 4.5), fill=KOYU)
    d.polygon(dilimli(85.5 - 12.5, 4.5), fill=PARLAK)
    cx = BOX * K / 2
    for s, fp, sz, bl, w in SATIR:
        # harf aralığı finaldeki 90'lı ölçümden; rakam değişince (30) aynı aralıkla yazılır, genişlik serbest
        tr = tracking(s.format(gun=90), fp, sz, w)
        yaz(d, s.format(gun=gun), fp, sz, bl, tr, cx)
    return im


def main():
    OUT.mkdir(exist_ok=True)
    for g in (90, 30):
        rozet(g).save(OUT / f"rozet_son{g}.png")
    # kontrol: finaldeki rozetle yan yana (1x)
    ref = Image.open(HERE.parent / "referans/meta_ekim26/z7.jpg").convert("RGB").crop((854, 430, 1033, 609))
    mine = Image.new("RGBA", (BOX, BOX), (12, 2, 4, 255))
    mine.alpha_composite(Image.open(OUT / "rozet_son90.png").resize((BOX, BOX), Image.LANCZOS))
    m30 = Image.new("RGBA", (BOX, BOX), (12, 2, 4, 255))
    m30.alpha_composite(Image.open(OUT / "rozet_son30.png").resize((BOX, BOX), Image.LANCZOS))
    sheet = Image.new("RGB", (BOX * 3 + 20, BOX), "white")
    sheet.paste(ref, (0, 0)); sheet.paste(mine.convert("RGB"), (BOX + 10, 0)); sheet.paste(m30.convert("RGB"), (2 * BOX + 20, 0))
    sheet.resize((sheet.width * 3, sheet.height * 3), Image.LANCZOS).save(OUT / "_rozet_kontrol.png")
    print(OUT)


if __name__ == "__main__":
    main()
