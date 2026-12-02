"""Zen Pırlanta — Ekim 26 hero metin katmanı (kod şablonu).

Kaynak: Meta'da yayındaki Ekim 26 "Tektaş Pırlanta Yüzük · Şimdi Çok Avantajlı" finalleri (1:1 z7, 9:16 z6).
Fontlar finalden kalibre edildi (kalibre/fk2.py, kerning dahil): ct satırı ve slogan Zona Pro Regular, ürün adı ve
güncel fiyat Zona Pro Bold, eski fiyat Zona Pro Regular. Rozet finalden ölçülerek yeniden çizildi (kaynak/rozet_yap.py).
4:5 finali yok: 1:1 düzeni korunarak türetildi (metin bloğu +45 px, logo alt boşluğu 75 px).
9:16: finalde üst satır Meta güvenli alanının 13 px üstünde, logo 3 px altında; metin bloğu ve rozet 20 px aşağı,
logo 4 px yukarı alındı.
  python sablon_kur.py  ->  sablon_ekim26.json"""
import json
from pathlib import Path

HERE = Path(__file__).parent
HEDEF = HERE / "sablon_ekim26.json"

# 1:1 finalden ölçülen değerler (kalibre/z7_kalibre.json)
CT = {"font": "regular", "size": 42, "tracking": -24.3, "baseline": 118, "center_x": 540.0}
AD = {"font": "bold", "size": 58, "tracking": -25.9, "baseline": 181, "center_x": 539.5}
SLOGAN = {"font": "regular", "size": 51, "tracking": -15.3, "baseline": 249, "center_x": 538.5}
FIYAT = {"center_x": 539.5, "baseline": 348, "gap": 17,
         "old": {"font": "regular", "size": 44, "tracking": -36.4, "baseline": 356, "pattern": "{amount} TL yerine"},
         "current": {"font": "bold", "size": 61, "tracking": -41.4,
                     "underline": {"y": 8, "kalinlik": 3, "pad_l": 2, "pad_r": 0, "color": "kirmizi"}}}
ROZET = [854, 430, 179, 179]
LOGO = [468, 936, 144, 81]          # alt kenar 1017 (1:1)

# format: (metin bloğu + rozet dikey kaydırması, logo alt kenarı, rozet yatay kaydırması)
# 9:16 finalinde rozet 30 px soldadır (dar kanvasta metne yakın durur)
DUZEN = {"1x1": (0, 1017, 0), "4x5": (45, 1275, 0), "9x16": (188, 1247, -30)}


def slotlar(fmt):
    dy, logo_alt, rdx = DUZEN[fmt]
    s = []
    s.append({"type": "image", "field": "rozet", "box": [ROZET[0] + rdx, ROZET[1] + dy, ROZET[2], ROZET[3]]})
    for field, st, req, minsz in (("urun_ct", CT, False, 34), ("urun_adi", AD, True, 44), ("slogan", SLOGAN, False, 40)):
        s.append({"type": "text", "field": field, "font": st["font"], "size": st["size"], "min_size": minsz,
                  "tracking": st["tracking"], "baseline": st["baseline"] + dy, "center_x": st["center_x"],
                  "align": "center", "ink_center": True, "buyuk_harf": True, "required": req, "color": "white",
                  "box": [65, st["baseline"] + dy - round(st["size"] * 0.86), 950, round(st["size"] * 1.12)]})
    f = json.loads(json.dumps(FIYAT))
    f["baseline"] += dy
    f["old"]["baseline"] += dy
    s.append({"type": "price_row", "center_x": f["center_x"], "baseline": f["baseline"], "gap": f["gap"],
              "old": {**f["old"], "color": "white"}, "current": {**f["current"], "color": "white"},
              "box": [65, f["baseline"] - 62, 950, 80], "min_scale": 0.75})
    s.append({"type": "image", "field": "logo", "variant": "light", "overlay_variant": "light",
              "box": [LOGO[0], logo_alt - LOGO[3], LOGO[2], LOGO[3]]})
    return s


def main():
    T = {
        "name": "Zen Pırlanta — Ekim 26 · Hero (metin katmanı)",
        "brand": "zen-pirlanta",
        "note": ("Ekim 26 'Şimdi Çok Avantajlı' hero düzeni. Metinler kodla, Zona Pro ile; rozet ve logo sabit görsel. "
                 "Zemin bu şablonda ajans finalinin metinsiz plakasıdır (önizleme ve doğrulama için); üretim AI "
                 "şablonuyla (sablon_ekim26_yuzuk.json) yapılır."),
        "strict_safe_zone": True,
        "fonts": {
            "regular": {"file": "fonts/ZonaPro-Regular-TR.ttf", "kern": True},
            "bold": {"file": "fonts/ZonaPro-Bold.otf", "kern": True},
        },
        "colors": {"white": "#FFFFFF", "kirmizi": "#C10230", "bordo": "#4A0912", "siyah": "#070102"},
        "price_format": {"pattern": "{amount} TL", "thousands": ".", "decimal_sep": ",", "decimals": 0},
        "sabit_veri": {"slogan": "Şimdi Çok Avantajlı"},
        "veri_bol": [{"from": "urun", "pattern": r"(?i)^(\d+(?:[.,]\d+)?\s*(?:karat|ct)\.?)\s+(.+)$",
                      "fields": ["urun_ct", "urun_adi"]}],
        "assets": {"logo_light": "logo_light.png", "logo_dark": "logo_dark.png",
                   **{f"zemin_{f}": f"firsat/zemin_{f}.png" for f in DUZEN}},
        "asset_secimi": {"alan": "rozet", "varsayilan": None,
                         "secenekler": {"son90": {"rozet": "firsat/rozet_son90.png"},
                                        "son30": {"rozet": "firsat/rozet_son30.png"},
                                        "rozetsiz": {"rozet": None}}},
        "formats": {f: {"background": "siyah", "background_image": f"zemin_{f}", "slots": slotlar(f)} for f in DUZEN},
        "fields": {
            "urun": "Ürün adı tek metin, siteden: '0,70 Karat Tektaş Pırlanta Yüzük' -> üst satır '0,70 KARAT', "
                    "kalın satır 'TEKTAŞ PIRLANTA YÜZÜK' (Türkçe büyük harf otomatik). Karat yoksa tek kalın satır. "
                    "İstenirse urun_ct / urun_adi ayrı verilir.",
            "price": "Güncel fiyat (TL, tam sayı) — kalın, altı kırmızı çizgili",
            "old_price": "Eski fiyat: 'XX.XXX TL yerine'. Verilmezse veya güncelden büyük değilse yalnız güncel fiyat ortalanır.",
            "rozet": "Zorunlu seçim, varsayılan yok: 'son90' | 'son30' | 'rozetsiz'. Ürün sayfasında bu rozet olmadığı için "
                     "her işte Sahip seçer; seçilmezse iş üretilmez.",
            "slogan": "Varsayılan 'Şimdi Çok Avantajlı' (Ekim 26); işte değiştirilebilir.",
            "_sabit": "Logo, rozet görünümü, fontlar ve tüm konumlar değişmez.",
        },
        "video": {"audio": "audio/Zen_Jingle.aac", "fps": 30, "max_seconds": 10, "audio_fade_out": 1.0},
        "surum": {"ad": "Ekim 26 · Hero", "kaynak": "Meta Ekim 26 finalleri (z7 1:1, z6 9:16)", "tarih": "2026-10-17"},
    }
    HEDEF.write_text(json.dumps(T, ensure_ascii=False, indent=1), encoding="utf-8")
    print(HEDEF)


if __name__ == "__main__":
    main()
