"""Fırsat şablonu esneklik testi: farklı ürün adı / fiyat uzunlukları, eski fiyatsız, sınır durumları."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parents[1]))
from build_sheets import sheet  # noqa: E402
from render import TemplateError, render  # noqa: E402

T = json.loads((HERE / "sablon_firsat.json").read_text(encoding="utf-8"))
OUT = HERE / "out" / "firsat"
CASES = [
    ("Referans", {"urun": "0,70 ct Tektaş", "price": 73990, "old_price": 75990}),
    ("Kısa fiyat", {"urun": "0,30 ct Tektaş", "price": 9990, "old_price": 12990}),
    ("6 haneli fiyat", {"urun": "1,00 ct Tektaş", "price": 189990, "old_price": 214990}),
    ("ct yok", {"urun": "Pırlanta Tektaş", "price": 39990, "old_price": 44990}),
    ("Eski fiyat yok", {"urun": "0,50 ct Tektaş", "price": 54990}),
    ("Uzun ad (küçülür)", {"urun": "0,50 ct Tektaş Pırlanta Yüzük", "price": 54990, "old_price": 59990}),
    ("Çok uzun (reddedilir)", {"urun": "0,50 ct Beyaz Altın Tektaş Pırlanta Nişan Yüzüğü Modeli", "price": 1, "old_price": 2}),
]

if __name__ == "__main__":
    imgs, titles = [], []
    for name, data in CASES:
        try:
            img, rep = render(T, "4x5", data, {}, HERE)
            r = {x["slot"]: x for x in rep if x.get("slot") in ("urun", "price_row")}
            print(f"{name:24s} ad ölçek={r['urun']['olcek']} fiyat ölçek={r['price_row']['olcek']} "
                  f"ad={r['urun']['metin']} fiyat={r['price_row']['metin']}", [x for x in rep if "uyari" in x] or "")
            imgs.append(img); titles.append(name)
        except TemplateError as e:
            print(f"{name:24s} HATA -> {e}")
    sheet(imgs, titles, 0.34, 3, OUT / "pano_testler_4x5.png")
    data = CASES[2][1]
    fm = [render(T, f, data, {}, HERE)[0] for f in ("1x1", "4x5", "9x16")]
    sheet(fm, ["1:1", "4:5", "9:16"], 0.36, 3, OUT / "pano_formatlar.png")
    dbg, _ = render(T, "9x16", CASES[0][1], {}, HERE, debug=True)
    dbg.convert("RGB").save(OUT / "debug_9x16.png")
    ov, _ = render(T, "9x16", CASES[0][1], {}, HERE, overlay=True)
    ov.save(OUT / "overlay_9x16.png")
    print("ok")
