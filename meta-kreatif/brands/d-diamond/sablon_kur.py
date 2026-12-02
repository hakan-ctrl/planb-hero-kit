"""D Diamond — Ekim 26 hero metin katmanı (kod şablonu).

Kaynak: Meta'da yayındaki Ekim 26 "Işıltısı Büyük, Fiyatı Şimdi Daha Özel" finalleri (1:1 dd1_1080, 4:5 dd1,
9:16 dd1_reels). Font Aviano Sans (kalibre/fk2.py, kerning dahil). Başlığın ilk satırı finalde Aviano Bold'dan
kalın: Bold + 16/1000 em kontur. Hap kutusu kodla çizildi (kaynak/hap_yap.py).
Düzeltmeler: 4:5 finalinde metin bloğu 10–11 px sola kaymış, 1:1'de başlık 8 px sağda — hepsi 540'a ortalandı.
9:16 (reels finali): başlığın üstü Meta güvenli alanının 15 px dışında -> metin bloğu 30 px aşağı, logo 4 px yukarı.
  python sablon_kur.py  ->  sablon_ekim26.json"""
import json
from pathlib import Path

HERE = Path(__file__).parent
HEDEF = HERE / "sablon_ekim26.json"
HAP = json.loads((HERE / "firsat" / "hap.json").read_text())

# 1:1 değerleri (kalibre/dd1x1_kal.json + görsel karşılaştırma)
B1 = {"font": "bold_kalin", "size": 75, "tracking": 5.0}
B2 = {"font": "regular", "size": 64, "tracking": -19.9}
URUN = {"font": "bold", "size": 40, "tracking": -17.0}
ESKI = {"font": "regular", "size": 47, "tracking": -5.0}
YENI = {"font": "bold", "size": 63, "tracking": 7.5}
GAP = 31

# format: başlık ölçeği, alt blok ölçeği, baseline'lar (b1, b2, ürün, fiyat), hap üst y, logo kutusu (mürekkep)
DUZEN = {
    "1x1": {"ks": 1.0, "ka": 1.0, "b1": 118, "b2": 183, "urun": 810, "fiyat": 882, "hap_y": 689,
            "logo": [343, 944, 395, 60]},
    "4x5": {"ks": 1.0755, "ka": 1.0755, "b1": 166, "b2": 237, "urun": 1044, "fiyat": 1122, "hap_y": 914,
            "logo": [343, 1211, 395, 60]},
    "9x16": {"ks": 1.0, "ka": 0.906, "b1": 297 + 30, "b2": 363 + 30, "urun": 1033 + 30, "fiyat": 1098 + 30,
             "hap_y": 923 + 30, "logo": [319, 1180, 442, 68]},
}


def metin(field, st, k, baseline, req, stroke=False):
    size = round(st["size"] * k)
    s = {"type": "text", "field": field, "font": st["font"], "size": size, "min_size": round(size * 0.75),
         "tracking": st["tracking"], "baseline": baseline, "center_x": 540, "align": "center", "ink_center": True,
         "buyuk_harf": True, "required": req, "color": "yazi",
         "box": [65, baseline - round(size * 0.75), 950, round(size * 0.95)]}
    if stroke:
        s["stroke"] = True
    return s


def slotlar(fmt):
    D = DUZEN[fmt]
    ks, ka = D["ks"], D["ka"]
    hw, hh = HAP[fmt]["kutu"]
    g = HAP[fmt]["golge_payi"]
    s = [
        metin("baslik1", B1, ks, D["b1"], False, stroke=True),
        metin("baslik2", B2, ks, D["b2"], False),
        {"type": "image", "field": f"hap_{fmt}", "box": [540 - hw // 2 - g, D["hap_y"] - g, hw + 2 * g, hh + 2 * g]},
        metin("urun", URUN, ka, D["urun"], True),
        {"type": "price_row", "center_x": 540, "baseline": D["fiyat"], "gap": round(GAP * ka),
         "old": {"font": ESKI["font"], "size": round(ESKI["size"] * ka), "tracking": ESKI["tracking"], "color": "yazi",
                 "strike": {"color": "yazi", "at": 0.46, "width_ratio": 0.074, "pad_l": -1, "pad_r": 1}},
         "current": {"font": YENI["font"], "size": round(YENI["size"] * ka), "tracking": YENI["tracking"], "color": "yazi"},
         "box": [65, D["fiyat"] - round(70 * ka), 950, round(80 * ka)], "min_scale": 0.75},
        {"type": "image", "field": "logo", "variant": "dark", "overlay_variant": "dark", "box": D["logo"]},
    ]
    return s


def main():
    T = {
        "name": "D Diamond — Ekim 26 · Hero (metin katmanı)",
        "brand": "d-diamond",
        "note": ("Ekim 26 'Işıltısı Büyük, Fiyatı Şimdi Daha Özel' hero düzeni. Metinler kodla, Aviano Sans ile; hap kutusu "
                 "ve logo sabit görsel. Zemin bu şablonda ajans finalinin metinsiz plakasıdır (önizleme ve doğrulama); "
                 "üretim AI şablonuyla (sablon_ekim26_yuzuk.json)."),
        "strict_safe_zone": True,
        "fonts": {
            "regular": {"file": "fonts/AvianoSansRegular.otf", "kern": True},
            "bold": {"file": "fonts/AvianoSansBold.otf", "kern": True},
            "bold_kalin": {"file": "fonts/AvianoSansBold.otf", "kern": True, "stroke": 16},
        },
        "colors": {"yazi": "#343432", "logo": "#53575A", "beyaz": "#FFFFFF", "sampanya": "#E3D57A"},
        "price_format": {"pattern": "{amount} TL", "thousands": ".", "decimal_sep": ",", "decimals": 0},
        "sabit_veri": {"baslik1": "Işıltısı Büyük,", "baslik2": "Fiyatı Şimdi Daha Özel"},
        "assets": {"logo_dark": "logo_dark.png", "logo_light": "logo_light.png",
                   **{f"zemin_{f}": f"firsat/zemin_{f}.png" for f in DUZEN}},
        "asset_secimi": {"alan": "rozet", "varsayilan": None, "secenekler": {
            "son90": {f"hap_{f}": f"firsat/hap_son90_{f}.png" for f in DUZEN},
            "son30": {f"hap_{f}": f"firsat/hap_son30_{f}.png" for f in DUZEN},
            "rozetsiz": {f"hap_{f}": None for f in DUZEN}}},
        "formats": {f: {"background": "sampanya", "background_image": f"zemin_{f}", "slots": slotlar(f)} for f in DUZEN},
        "fields": {
            "urun": "Ürün adı, siteden tek satır: '0,50 Karat Tektaş Pırlanta Yüzük' (Türkçe büyük harf otomatik).",
            "price": "Güncel fiyat (TL, tam sayı) — kalın",
            "old_price": "Eski fiyat, üstü çizili. Sitede eski fiyat görünmüyor: brief'ten verilir; yoksa yalnız güncel fiyat ortalanır.",
            "rozet": "Zorunlu seçim, varsayılan yok: 'son90' | 'son30' | 'rozetsiz'. Ürün sayfasında bu rozet olmadığı için "
                     "her işte Sahip seçer; seçilmezse iş üretilmez.",
            "baslik1": "Varsayılan 'Işıltısı Büyük,' (Ekim 26); işte değiştirilebilir.",
            "baslik2": "Varsayılan 'Fiyatı Şimdi Daha Özel'; işte değiştirilebilir.",
            "_sabit": "Logo, hap kutusu görünümü, fontlar ve tüm konumlar değişmez.",
        },
        "video": {"audio": "audio/DD_Jingle.aac", "fps": 30, "max_seconds": 10, "audio_fade_out": 1.0},
        "surum": {"ad": "Ekim 26 · Hero", "kaynak": "Meta Ekim 26 finalleri (dd1_1080 1:1, dd1 4:5, dd1_reels 9:16)",
                  "tarih": "2026-10-17"},
    }
    HEDEF.write_text(json.dumps(T, ensure_ascii=False, indent=1), encoding="utf-8")
    print(HEDEF)


if __name__ == "__main__":
    main()
