"""Kontrol panosu: görselleri yan yana küçültüp etiketleyerek tek PNG'ye yazar."""
from pathlib import Path

from PIL import Image, ImageDraw


def sheet(imgs, labels, scale, cols, out, pad=24, bg=(24, 24, 24)):
    ims = [(i if isinstance(i, Image.Image) else Image.open(i)).convert("RGB") for i in imgs]
    ims = [i.resize((max(1, round(i.width * scale)), max(1, round(i.height * scale)))) for i in ims]
    rows = [ims[k:k + cols] for k in range(0, len(ims), cols)]
    W = max(sum(i.width for i in r) + pad * (len(r) + 1) for r in rows)
    H = sum(max(i.height for i in r) + pad + 28 for r in rows) + pad
    S = Image.new("RGB", (W, H), bg)
    d = ImageDraw.Draw(S)
    y, n = pad, 0
    for r in rows:
        x = pad
        for i in r:
            d.text((x, y), str(labels[n]) if n < len(labels) else "", fill=(220, 220, 220))
            S.paste(i, (x, y + 22))
            x += i.width + pad
            n += 1
        y += max(i.height for i in r) + pad + 28
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    S.save(out)
    return out
