"""Font boyutlarını referans reklamdaki ölçülen mürekkep genişliklerine eşitler.

Font dosyası değiştiğinde (placeholder -> gerçek marka fontu) bir kez çalıştırılır; baseline'lar,
kolon merkezleri ve logo kutusu değişmez, yalnızca font boyutları yeniden hesaplanır.
  python kalibre.py sablon_hero.json
"""
import json
import sys
from pathlib import Path

from PIL import ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from render import Fonts  # noqa: E402


def ink_w(font, text, tr=0.0):
    b = font.getbbox(text, anchor="ls")
    return b[2] - b[0] + tr * max(len(text) - 1, 0)


def solve(fonts, key, text, target):
    lo, hi = 8, 400
    while lo < hi:  # hedef genişliği geçmeyen en büyük boyut
        mid = (lo + hi + 1) // 2
        if ink_w(fonts.get(key, mid), text, fonts.tracking(key, mid)) <= target:
            lo = mid
        else:
            hi = mid - 1
    return lo


def main(path):
    p = Path(path)
    T = json.loads(p.read_text(encoding="utf-8"))
    fonts = Fonts(T["fonts"], p.parent)
    cal = T["calibration"]
    texts = cal["texts"]
    for fmt, targets in cal["ink_width"].items():
        sizes = {role: solve(fonts, role, texts[role], w) for role, w in targets.items()}
        for s in T["formats"][fmt]["slots"]:
            if s["type"] == "text" and s["font"] in sizes:
                s["size"] = sizes[s["font"]]
                s["min_size"] = round(sizes[s["font"]] * 0.8)
            if s["type"] == "price_block":
                s["label"]["size"] = sizes["label"]
                s["price"]["size"] = sizes["price"]
                s["suffix"]["size"] = sizes["label"]
        got = {r: round(ink_w(fonts.get(r, sizes[r]), texts[r], fonts.tracking(r, sizes[r]))) for r in sizes}
        print(fmt, " ".join(f"{r}={sizes[r]}px ({got[r]}/{targets[r]})" for r in sizes))
    p.write_text(json.dumps(T, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "sablon_hero.json")
