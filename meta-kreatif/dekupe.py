"""Beyaz zeminli packshot'tan ürün dekupesi (yerel, kredisiz).

Model: rembg BiRefNet-general (yüksek detay) -> alfa matı; beyaz zemin artığı için kenar renk arındırma.
Kullanım: python dekupe.py kaynak.jpg cikti.png [--model birefnet-general|isnet-general-use]
"""
import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter


def decontaminate(rgba: Image.Image, bg=(255, 255, 255)) -> Image.Image:
    """Yarı saydam kenarlardaki beyaz zemin rengini geri çıkarır: C = (I - (1-a)*B) / a."""
    a = np.asarray(rgba).astype(np.float32)
    rgb, al = a[..., :3], a[..., 3:4] / 255.0
    B = np.array(bg, np.float32)
    safe = np.clip(al, 1e-3, 1)
    fg = (rgb - (1 - al) * B) / safe
    fg = np.where(al > 0.98, rgb, np.clip(fg, 0, 255))
    return Image.fromarray(np.concatenate([fg, al * 255], -1).astype(np.uint8), "RGBA")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("out")
    ap.add_argument("--model", default="birefnet-general")
    a = ap.parse_args()
    from rembg import new_session, remove
    src = Image.open(a.src).convert("RGB")
    sess = new_session(a.model)
    # yumuşak alfa: ham model maskesi (post-process kapalı) + hafif kontrast — ince metal kenarları korunur
    cut = remove(src, session=sess, post_process_mask=False)
    al = np.asarray(cut.getchannel("A")).astype(np.float32) / 255.0
    al = np.clip((al - 0.06) / 0.88, 0, 1)  # zemin sisini sıfırla, çekirdeği tam opak yap
    cut.putalpha(Image.fromarray((al * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6)))
    cut = decontaminate(cut)
    bb = cut.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox()
    if not bb:
        sys.exit("HATA: boş maske")
    cut = cut.crop(bb)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    cut.save(a.out)
    al = np.asarray(cut.getchannel("A"))
    print(f"{a.out}: {cut.size}, opak %{(al > 250).mean() * 100:.1f}, yarı saydam %{((al > 8) & (al <= 250)).mean() * 100:.1f}")


if __name__ == "__main__":
    main()
