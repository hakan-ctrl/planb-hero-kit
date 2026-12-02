"""BD logo SVG'lerinden zemin katmanını (Layer_2) kaldırır, şeffaf yüksek çözünürlüklü PNG + kırpılmış SVG üretir.

Çıktılar (brands/blue-diamond/):
  logo_dark.png / logo_dark.svg   -> lacivert logo, şeffaf zemin (açık zeminler için)
  logo_light.png / logo_light.svg -> beyaz logo, şeffaf zemin (koyu zeminler için)
"""
import re
import sys
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

HERE = Path(__file__).parent
SRC = HERE / "src"
SCALE = 8  # 595.3 birim -> ~4760 px genişlik

JOBS = {"logo_dark": SRC / "Logo.svg", "logo_light": SRC / "Logo_beyaz.svg"}


def strip_background(svg: str) -> str:
    out, n = re.subn(r'<g id="Layer_2">.*?</g>', "", svg, count=1, flags=re.S)
    if n != 1:
        raise SystemExit("Zemin katmanı (Layer_2) bulunamadı — SVG yapısı değişmiş olabilir")
    return out


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        for name, path in JOBS.items():
            svg = strip_background(path.read_text(encoding="utf-8"))
            vb = [float(v) for v in re.search(r'viewBox="([^"]+)"', svg).group(1).split()]
            w, h = round(vb[2] * SCALE), round(vb[3] * SCALE)
            svg_sized = svg.replace("<svg ", f'<svg width="{w}" height="{h}" ', 1)
            page.set_viewport_size({"width": w, "height": h})
            page.set_content(f'<html><body style="margin:0;background:transparent">{svg_sized}</body></html>')
            raw = HERE / f"_{name}_full.png"
            page.locator("svg").screenshot(path=str(raw), omit_background=True)
            im = Image.open(raw).convert("RGBA")
            bb = im.getchannel("A").getbbox()
            if not bb:
                raise SystemExit(f"{name}: render boş çıktı")
            pad = 0  # mürekkep sınırı: şablondaki logo kutusu = logonun görünen alanı
            crop = im.crop((max(bb[0] - pad, 0), max(bb[1] - pad, 0), min(bb[2] + pad, w), min(bb[3] + pad, h)))
            crop.save(HERE / f"{name}.png")
            # kırpılmış SVG: viewBox içeriğe daraltılır (vektör kaynağı korunur)
            x0, y0 = (bb[0] - pad) / SCALE + vb[0], (bb[1] - pad) / SCALE + vb[1]
            cw, ch = crop.width / SCALE, crop.height / SCALE
            cropped_svg = re.sub(r'viewBox="[^"]+"', f'viewBox="{x0:.1f} {y0:.1f} {cw:.1f} {ch:.1f}"', svg, count=1)
            (HERE / f"{name}.svg").write_text(cropped_svg, encoding="utf-8")
            raw.unlink()
            print(f"{name}: {crop.size[0]}x{crop.size[1]} px, oran {crop.size[0] / crop.size[1]:.2f}:1, "
                  f"içerik viewBox {x0:.1f} {y0:.1f} {cw:.1f} {ch:.1f}")
        browser.close()


if __name__ == "__main__":
    sys.exit(main())
