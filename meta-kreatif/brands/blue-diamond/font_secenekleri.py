"""Font eşleşme seçeneklerini tam şablonda karşılaştırır: her seçenek referans genişliklerine kalibre edilir,
baseline'lar referansa yeniden hizalanır, 4:5 güncel varyant render edilir ve referansla yan yana konur.
  python font_secenekleri.py            -> out/pano_font_secenekleri.png
  python font_secenekleri.py --apply A  -> seçilen seçeneği sablon_hero.json'a yazar
"""
import copy
import json
import sys
from pathlib import Path

from PIL import Image

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parents[1]))
sys.path.insert(0, str(HERE))
from build_sheets import sheet  # noqa: E402
from dogrula import clean_plate, exact_template, ref_img  # noqa: E402
from hizala import measure  # noqa: E402
from kalibre import solve, ink_w  # noqa: E402
from render import Fonts, render  # noqa: E402

NR_IT = {"file": "fonts/Newsreader-Italic.ttf"}
LC = {"file": "fonts/LibreCaslonDisplay-Regular.ttf"}
OPTIONS = {
    "1": ("Newsreader İtalik + Libre Caslon Display", {
        "head_1": {**NR_IT, "axes": {"wght": 380, "opsz": 72}},
        "head_2": {**NR_IT, "axes": {"wght": 580, "opsz": 72}},
        "label": {**LC, "tracking": -40},
        "price": {**LC, "tracking": -45}}),
    "2": ("Newsreader İtalik + Instrument Serif", {
        "head_1": {**NR_IT, "axes": {"wght": 380, "opsz": 72}},
        "head_2": {**NR_IT, "axes": {"wght": 580, "opsz": 72}},
        "label": {"file": "fonts/InstrumentSerif.ttf"},
        "price": {"file": "fonts/InstrumentSerif.ttf"}}),
    "3": ("Tek aile: Newsreader", {
        "head_1": {**NR_IT, "axes": {"wght": 380, "opsz": 72}},
        "head_2": {**NR_IT, "axes": {"wght": 580, "opsz": 72}},
        "label": {"file": "fonts/Newsreader.ttf", "axes": {"wght": 400, "opsz": 72}},
        "price": {"file": "fonts/Newsreader.ttf", "axes": {"wght": 400, "opsz": 72}}}),
}


def build(T0, fonts):
    T = copy.deepcopy(T0)
    T["fonts"] = fonts
    F = Fonts(fonts, HERE)
    cal = T["calibration"]
    for fmt, targets in cal["ink_width"].items():
        sizes = {r: solve(F, r, cal["texts"][r], w) for r, w in targets.items()}
        for s in T["formats"][fmt]["slots"]:
            if s["type"] == "text" and s["font"] in sizes:
                s["size"], s["min_size"] = sizes[s["font"]], round(sizes[s["font"]] * 0.8)
            if s["type"] == "price_block":
                s["label"]["size"] = s["suffix"]["size"] = sizes["label"]
                s["price"]["size"] = sizes["price"]
    # baseline hizalaması (yalnızca dikey + logo)
    E = exact_template(T)
    for fmt in cal["ink_width"]:
        res = measure(E, fmt)
        for s in T["formats"][fmt]["slots"]:
            f = s.get("field")
            if f in ("headline_1", "headline_2"):
                s["baseline"] += res[f][1]
            if s["type"] == "price_block":
                s["label"]["baseline"] += res["label"][1]
                s["price"]["baseline"] += res["price"][1]
    return T


if __name__ == "__main__":
    tp = HERE / "sablon_hero.json"
    T0 = json.loads(tp.read_text(encoding="utf-8"))
    data = json.loads((HERE / "demo_data.json").read_text(encoding="utf-8"))
    if "--apply" in sys.argv:
        key = sys.argv[sys.argv.index("--apply") + 1]
        T = build(T0, OPTIONS[key][1])
        T["note"] = T["note"].split(" FONT:")[0] + f" FONT: seçenek {key} — {OPTIONS[key][0]} (OFL)."
        tp.write_text(json.dumps(T, ensure_ascii=False, indent=2), encoding="utf-8")
        print("uygulandı:", key, OPTIONS[key][0])
        sys.exit()
    plate = clean_plate("4x5")
    imgs, titles = [ref_img("4x5")], ["Referans"]
    for k, (name, fonts) in OPTIONS.items():
        T = build(T0, fonts)
        img, rep = render(T, "4x5", data, {"background": plate}, HERE)
        img.convert("RGB").save(HERE / "out" / f"font_{k}_4x5.png")
        imgs.append(img)
        titles.append(f"{k} · {name}")
        sz = {s.get("field", s["type"]): s.get("size") or (s["label"]["size"], s["price"]["size"])
              for s in T["formats"]["4x5"]["slots"] if s["type"] in ("text", "price_block")}
        print(k, name, sz, [r for r in rep if "uyari" in r] or "")
    sheet(imgs, titles, 0.42, 4, HERE / "out" / "pano_font_secenekleri.png")
    # yakın plan: başlık + fiyat bloğu, referans ve seçenekler alt alta
    from PIL import ImageDraw, ImageFont
    L = ImageFont.truetype("/usr/share/fonts/truetype/google-fonts/Poppins-Medium.ttf", 24)
    crops = [(100, 100, 980, 350), (200, 950, 880, 1075)]
    ch = sum(b[3] - b[1] for b in crops) + 10
    Z = Image.new("RGB", (900 + 170, len(imgs) * (ch + 16)), (235, 235, 235))
    d = ImageDraw.Draw(Z)
    for i, (im, t) in enumerate(zip(imgs, titles)):
        y = i * (ch + 16)
        d.text((12, y + ch // 2 - 14), t.split(" · ")[0], font=L, fill=(158, 28, 32) if i == 0 else (20, 20, 20))
        yy = y
        for b in crops:
            c = im.convert("RGB").crop(b)
            Z.paste(c, (160 + (900 - c.width) // 2, yy))
            yy += c.height + 10
    Z.save(HERE / "out" / "pano_font_yakin.png")
    print("ok")
