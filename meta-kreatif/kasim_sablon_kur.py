"""1-11 Kasım packshot (kod, kredisiz) şablonları: BD = Ekim 26 kod şablonu + Son 10 kutusu;
Zen/DD = kilitli Ekim 26 · Yüzük metin katmanı + zemin kütüphanesi plakası + gerçek packshot dekupe."""
import json, copy, sys
from pathlib import Path
from PIL import Image
R = Path(__file__).parent / "brands"
# BD
s = json.loads((R / "blue-diamond/sablon_ekim26.json").read_text())
for f in ("1x1", "4x5", "9x16"):
    s["assets"][f"kutu_{f}"] = f"firsat/kutu10_{f}.png"
s["uretim"]["video"] = ["1x1", "4x5", "9x16"]
s["name"] = "1-11 Kasım · Packshot (BD)"; s["note"] = "Ekim 26 kod şablonu, kırmızı kutu Son 10 Günün En Düşük Fiyatı."
(R / "blue-diamond/sablon_kasim_packshot.json").write_text(json.dumps(s, ensure_ascii=False, indent=1))
# Zen / DD
for marka, zemin in (("zen-pirlanta", sys.argv[1]), ("d-diamond", sys.argv[2])):
    s = json.loads((R / marka / "sablon_ekim26_yuzuk.json").read_text())
    s.pop("kilit", None)
    U = s["uretim"]; U.pop("ai", None)
    U["motor"], U["sahne"], U["video_hareket"] = "kod", "plaka", "sabit"
    m = Image.open(zemin).convert("RGB").resize((1080, 1920), Image.LANCZOS)
    d = R / marka / "firsat"; zb = {}
    t9 = U["urun_alani"]["9x16"]["taban"]
    for f, H in (("1x1", 1080), ("4x5", 1350), ("9x16", 1920)):
        y = max(0, min(1920 - H, t9 - U["urun_alani"][f]["taban"]))
        m.crop((0, y, 1080, y + H)).save(d / f"kasim_zemin_{f}.png"); zb[f] = f"firsat/kasim_zemin_{f}.png"
    U["zemin_bos"] = zb
    s["name"] = f"1-11 Kasım · Packshot ({marka})"
    (R / marka / "sablon_kasim_packshot.json").write_text(json.dumps(s, ensure_ascii=False, indent=1))
print("ok")
