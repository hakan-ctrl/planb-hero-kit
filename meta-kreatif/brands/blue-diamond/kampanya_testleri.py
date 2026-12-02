"""Kampanya başlığı esneklik testi: gerçek BD kampanya metinleri + sınır durumları."""
import json
import sys
from pathlib import Path

from PIL import Image

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parents[1]))
sys.path.insert(0, str(HERE))
from build_sheets import sheet  # noqa: E402
from render import TemplateError, render  # noqa: E402

T = json.loads((HERE / "sablon_hero.json").read_text(encoding="utf-8"))
OPT2 = [{"label": "0,50 ct.", "price": 39990}, {"label": "1,00 ct.", "price": 69990}]
CASES = [
    ("Referans metni", {"headline_1": "Su Yolu Bilekliklerde", "headline_2": "Işıltı Zamanı", "options": OPT2}),
    ("Kısa iki satır", {"headline_1": "Şimdi Moda", "headline_2": "Oval Pırlanta", "options": OPT2}),
    ("Tek satır (kalın)", {"headline_1": "", "headline_2": "Tamtur Zamanı", "options": OPT2}),
    ("Tek fiyat", {"headline_1": "0,50 Karat", "headline_2": "Lotus Tektaş Yüzük",
                   "options": [{"label": "", "price": 43990}]}),
    ("Uzun metin (küçülür)", {"headline_1": "Yeni Sezon Pırlanta Bilekliklerde",
                              "headline_2": "Işıltı Zamanı Başladı", "options": OPT2}),
    ("Çok uzun (reddedilir)", {"headline_1": "Sevgililer Gününe Özel Tüm Su Yolu Pırlanta Bilekliklerde",
                               "headline_2": "Işıltı Zamanı", "options": OPT2}),
]

if __name__ == "__main__":
    out = HERE / "out"
    plates = {f: Image.open(out / f"zemin_{f}.png") for f in ("4x5", "9x16")}
    imgs, titles = [], []
    for name, data in CASES:
        try:
            img, rep = render(T, "4x5", data, {"background": plates["4x5"]}, HERE)
            g = [r for r in rep if r.get("slot") == "kampanya_basligi"][0]
            print(f"{name:24s} satır={g['satir']} ölçek={g['olcek']} boyut={g['boyutlar']}")
            imgs.append(img); titles.append(name)
        except TemplateError as e:
            print(f"{name:24s} HATA -> {e}")
    sheet(imgs, titles, 0.36, 3, out / "pano_kampanya_basligi.png")
    # 9:16'da tek satır + uzun metin
    imgs9 = []
    for name, data in (CASES[2], CASES[4]):
        img, _ = render(T, "9x16", data, {"background": plates["9x16"]}, HERE, variant="taksit")
        imgs9.append(img)
    sheet(imgs9, ["9:16 · tek satır · taksit", "9:16 · uzun metin · taksit"], 0.36, 2,
          out / "pano_kampanya_basligi_9x16.png")
    print("ok")
