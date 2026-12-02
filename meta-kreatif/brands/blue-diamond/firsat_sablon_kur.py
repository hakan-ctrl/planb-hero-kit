"""sablon_firsat.json'u ölçüm (olcum.json) + varlıklar (varlik.json) + font kalibrasyonundan üretir.
9:16: tüm kompozisyon 60px yukarı (Meta safe zone alt 672px; hero şablonundaki kararla aynı), zemin de kaydırılır.
  python firsat_sablon_kur.py"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from firsat_kalibre import kalibre  # noqa: E402

REF = HERE / "referans" / "firsat"
OLC = json.loads((REF / "olcum.json").read_text())
VAR = json.loads((HERE / "firsat" / "varlik.json").read_text())
SHIFT = {"1x1": 0, "4x5": 0, "9x16": -60}

BASE = {
    "name": "Blue Diamond — Son 90 Gün Fırsat",
    "brand": "blue-diamond",
    "note": ("Referans: '0,70 ct Tektaş — Son 90 Günün En Düşük Fiyatı' (1:1, 4:5, 9:16). Değişken: ürün adı "
             "(ince ct + kalın ad) ve eski/güncel fiyat. Sabit: kırmızı kutu ve 3 taksit rozeti referanstan piksel "
             "birebir kesildi, logo vektör. Zemin: referanstan yazılar silinmiş plaka (yüzük dahil). 9:16 tüm "
             "kompozisyon Meta safe zone için 60px yukarı. FONT (yer tutucu, OFL): Noto Serif Display İtalik "
             "430 ince + Source Serif 4 İtalik 800 kalın + Libre Caslon Display (+kontur). Gerçek fontlar gelince: firsat_sablon_kur.py"),
    "strict_safe_zone": True,
    "fonts": {
        "head_light": {"file": "fonts/NotoSerifDisplay-Italic.ttf", "axes": {"wght": 430, "wdth": 100}},
        "head_bold": {"file": "fonts/SourceSerif4-Italic.ttf", "axes": {"wght": 800, "opsz": 60}, "word_space": 90},
        "price": {"file": "fonts/LibreCaslonDisplay-Regular.ttf", "stroke": 12.5},
        "price_old": {"file": "fonts/LibreCaslonDisplay-Regular.ttf", "stroke": 8},
    },
    "colors": {"white": "#FFFFFF", "navy": "#002856", "kirmizi": "#A00000", "cizgi": "#840000"},
    "price_format": {"pattern": "{amount} TL", "thousands": ".", "decimal_sep": ",", "decimals": 0},
}


# 9:16 logo referansta diğer formatlara göre küçük (fiyat satırının %75'i; 4:5'te %84). 4:5 oranına getirildi,
# alt kenar Meta safe zone sınırında (1248).
LOGO_KUTU = {"9x16": [324, 1156, 432, 92]}


def shift_plate(fmt, dy):
    src = Image.open(HERE / "firsat" / f"zemin_{fmt}.png").convert("RGB")
    if not dy:
        return f"firsat/zemin_{fmt}.png"
    k = -dy  # yukarı kaydır
    uzun = HERE / "firsat" / f"zemin_{fmt}_uzun.png"
    if uzun.exists():  # firsat_alt_uzat.py çıktısı: saten alta kadar devam eder, yalnız kırpılır
        out = np.asarray(Image.open(uzun).convert("RGB"))[k:k + src.height]
    else:  # alttan ayna ile doldur
        a = np.asarray(src)
        out = np.concatenate([a[k:], a[-1:-k - 1:-1]], 0)
    name = f"firsat/zemin_{fmt}_sz.png"
    Image.fromarray(out).save(HERE / name)
    return name


def build():
    T = json.loads(json.dumps(BASE))
    cal = kalibre(T)
    T["assets"] = {"logo_dark": "logo_dark.png", "logo_light": "logo_light.png"}
    T["formats"] = {}
    for fmt, o in OLC.items():
        dy, c, v = SHIFT[fmt], cal[fmt], VAR[fmt]
        T["assets"][f"zemin_{fmt}"] = shift_plate(fmt, dy)
        T["assets"][f"kutu_{fmt}"] = f"firsat/kutu_{fmt}.png"
        T["assets"][f"rozet_{fmt}"] = f"firsat/rozet_{fmt}.png"
        L, B, C, O = c["light"], c["bold"], c["cur"], c["old"]
        head_cx = (o["head_light"][0] + o["head_bold"][2] + 1) / 2
        head_top = min(o["head_light"][1], o["head_bold"][1]) + dy
        head_bot = max(o["head_light"][3], o["head_bold"][3]) + dy
        # ölçülen kırmızı çizgi -> rakam yüksekliğine oran
        from PIL import ImageFont  # noqa: F401
        from render import Fonts
        F = Fonts(T["fonts"], HERE)
        ink_h = -F.get("price_old", O["size"]).getbbox("0", anchor="ls")[1]
        st = o["strike"]
        strike_cy = {"1x1": 856.93, "4x5": 1049.43, "9x16": 1129.11}[fmt]  # kırmızılık profili ağırlık merkezi
        strike_th = {"1x1": 4.2, "4x5": 4.47, "9x16": 4.1}[fmt]
        price_cx = (o["old"][0] + o["cur"][2] + 1) / 2
        T["formats"][fmt] = {
            "background": "navy",
            "background_image": f"zemin_{fmt}",
            "slots": [
                {"type": "image", "field": f"rozet_{fmt}", "box": [v["rozet_box"][0], v["rozet_box"][1] + dy,
                                                                   v["rozet_box"][2], v["rozet_box"][3]]},
                {"type": "image", "field": f"kutu_{fmt}", "box": [v["kutu_box"][0], v["kutu_box"][1] + dy,
                                                                  v["kutu_box"][2], v["kutu_box"][3]]},
                {"type": "text_runs", "field": "urun", "color": "white",
                 "runs": [{"field": "urun_ct", "font": "head_light", "size": L["size"], "tracking": L["tracking"]},
                          {"field": "urun_adi", "font": "head_bold", "size": B["size"], "tracking": B["tracking"]}],
                 "split": {"from": "urun", "pattern": r"^(\d+(?:[.,]\d+)?\s*ct\.?)\s+(.+)$"},
                 "gap": round(B["pen_x"] - (L["pen_x"] + L["adv"]), 1),
                 "baseline": round((L["baseline"] + B["baseline"]) / 2) + dy,
                 "center_x": round(head_cx, 1),
                 "box": [65, head_top - 12, 950, head_bot - head_top + 24], "min_scale": 0.7},
                {"type": "price_row", "center_x": round(price_cx, 1), "baseline": round(C["baseline"]) + dy,
                 "gap": o["cur"][0] - o["old"][2] - 1,
                 "current": {"font": "price", "size": C["size"], "tracking": C["tracking"], "color": "white"},
                 "old": {"font": "price_old", "size": O["size"], "tracking": O["tracking"], "color": "white",
                         "baseline": round(O["baseline"]) + dy,
                         "strike": {"color": "cizgi", "at": round((O["baseline"] - strike_cy) / ink_h, 3),
                                    "width_ratio": round(strike_th / ink_h, 3), "pad_l": st[0] - o["old"][0],
                                    "pad_r": st[2] - o["old"][2] + 1}},
                 "box": [65, o["cur"][1] + dy - 12, 950, max(o["cur"][3], o["old"][3]) - o["cur"][1] + 24],
                 "min_scale": 0.75},
                {"type": "image", "field": "logo", "variant": "light", "overlay_variant": "light",
                 "box": LOGO_KUTU.get(fmt) or [o["logo"][0], o["logo"][1] + dy, o["logo"][2] - o["logo"][0] + 1,
                                               o["logo"][3] - o["logo"][1] + 1]},
            ],
        }
        print(fmt, {k: (x["corr"], x["size"], x["tracking"]) for k, x in c.items()})
    T["fields"] = {
        "urun": "Ürün adı tek metin: '0,70 ct Tektaş' -> ince '0,70 ct' + kalın 'Tektaş' otomatik bölünür. "
                "ct yoksa tamamı kalın. İstenirse urun_ct / urun_adi ayrı verilir.",
        "price": "Güncel fiyat (TL, tam sayı)",
        "old_price": "Eski fiyat, üstü kırmızı çizili. Verilmezse veya güncelden büyük değilse yalnız güncel fiyat ortalanır.",
        "_sabit": "Kırmızı kutu metni, 3 taksit rozeti, logo ve zemin değişmez.",
    }
    T["video"] = {"audio": "audio/BD_Jingle.aac", "fps": 30, "max_seconds": 10, "audio_fade_out": 1.0}
    eski = HERE / "sablon_firsat.json"
    if eski.exists():  # üretim ayarları (ürün alanı, boş zemin) kalibrasyondan bağımsız: koru
        T["uretim"] = json.loads(eski.read_text(encoding="utf-8")).get("uretim", {})
    eski.write_text(json.dumps(T, ensure_ascii=False, indent=2), encoding="utf-8")
    (HERE / "firsat" / "kalibrasyon.json").write_text(json.dumps(cal, indent=1))
    return T


if __name__ == "__main__":
    build()
    print("sablon_firsat.json yazıldı")
