#!/usr/bin/env python3
"""Kasım 2026 · ajans hero şablonları (BD, Zen, DD × A/B) — kilitsiz, PSD paketinden birebir.

Kaynak: brands/<marka>/kasim2026/ (ajans PSD'lerinden çıkarılmış katmanlar + yazı ölçüleri, kit eki kasim2026_<marka>).
Yazılar PSD'deki örnek metinle kalibre edilir (font, punto, tracking, renk, satır tabanı, alt çizgi): kalibrasyon
'kur' komutuyla brands/<marka>/kasim2026/sablon_<v>.json olarak yazılır.

  python kasim2026.py kur                       # 6 şablonu kalibre et, sapma raporu
  python kasim2026.py uret --marka zen --varyant A --data is.json (--sahne <dir> | --kesim urun.png) --cikti out --ad ZEN_<kod>_k26A [--video]

is.json: {"urun": "0,70 Karat Tektaş Pırlanta Yüzük", "price": 75990, "iddia": "son30",
          "isilti": [[fx, fy, boyut], ...] (isteğe bağlı, kesim modunda)}
--sahne: AI sahne klasörü (<fmt>.png, ürün + zemin hazır; sahne.json'da isilti). --kesim: şeffaf ürün → marka zeminine
yerleştirilir (önizleme; ajans istemindeki gerçek yansıma/ışıltı AI sahnesinden gelir).
9:16 = PSD'nin reels artboard'u (9x16), 9x16_story = story artboard'u; güvenli alana taşan öğeler (BD/Zen logo, BD B iddia) en az kaydırmayla içeri alınır.
"""
from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))

# 9x16 = Reels (alt arayüz geniş, alt sınır 1248); 9x16_story = Story (ajansın story artboard'u, alt sınır 1536)
FORMATS = {"1x1": (1080, 1080), "4x5": (1080, 1350), "9x16": (1080, 1920), "9x16_story": (1080, 1920)}
GUVENLI = {"1x1": (40, 40, 1040, 1040), "4x5": (40, 40, 1040, 1310), "9x16": (65, 270, 1015, 1248), "9x16_story": (65, 270, 1015, 1536)}
NEFES = 48

MARKA = {
    "bd": {
        "dir": "blue-diamond", "onek": "BD", "ses": "audio/BD_Jingle.aac",
        "varyant": {"A": "A", "B": "B"}, "fmt": {"1x1": "1x1", "4x5": "4x5", "9x16": "9x16_reels", "9x16_story": "9x16_story"},
        "artboard": {"1x1": "1080x1080_meta", "4x5": "1080x1350_meta", "9x16": "1080x1920_meta_reels", "9x16_story": "1080x1920_meta_story"},
        "olcum": {"A": "A/yazi_olcum_A.json", "B": "B/yazi_olcum_B.json"},
        "zemin": {"A": "zemin/BLUE_ARKA_PLAN.jpg", "B": "zemin/BLUE_ARKA_PLAN.jpg"},
        "font": {"IvyPrestoDisplay-SemiBold": "kasim2026/fontlar/ivy-presto-text-semi-bold.otf",  # YER TUTUCU
                 "IvyPrestoDisplay-SemiBoldItalic": "kasim2026/fontlar/ivy-presto-display-semi-bold.otf"},
        "yer_tutucu_font": ["IvyPrestoDisplay-SemiBold"], "buyuk": [],
        "iddia_metni": "Son {n} Günün En Düşük Fiyatı",
    },
    "zen": {
        "dir": "zen-pirlanta", "onek": "ZEN", "ses": "audio/Zen_Jingle.aac",
        "varyant": {"A": "A", "B": "B"},
        "fmt": {"1x1": "1080x1080_meta", "4x5": "1080x1350_meta", "9x16": "1080x1920_meta_reels", "9x16_story": "1080x1920_meta_story"},
        "olcum": {"A": "yazi_olcum_A.json", "B": "yazi_olcum_B.json"},
        "zemin": {"A": "zen_arka_plan.jpg", "B": "zen_arka_plan.jpg"},
        "font": {"ZonaPro-SemiBold": "kasim2026/font/ZonaPro-SemiBold.ttf",
                 "ZonaPro-SemiBoldItalic": "kasim2026/font/ZonaPro-SemiBoldItalic.ttf",
                 "ZonaPro-Regular": "kasim2026/font/ZonaPro-Regular.ttf"},  # ajans 27 Kas iletti (tam aile font/aile)
        "yer_tutucu_font": [], "buyuk": ["iddia"],
        "iddia_metni": "Son {n} Günün En Düşük Fiyatı",
    },
    "dd": {
        "dir": "d-diamond", "onek": "DD", "ses": "audio/DD_Jingle.aac",
        "varyant": {"A": "A_altin_saten", "B": "B_beyaz_kristal"},
        "fmt": {"1x1": "1080x1080_meta", "4x5": "1080x1350_meta", "9x16": "1080x1920_meta_reels", "9x16_story": "1080x1920_meta_story"},
        "olcum": {"A": "A_altin_saten/yazi_olcum_A.json", "B": "B_beyaz_kristal/yazi_olcum_B.json"},
        "zemin": {"A": "A_altin_saten/D_Diamond_arka_plan.jpg", "B": "#FFFFFF"},
        "font": {"AvianoSansBold": "kasim2026/fontlar/Aviano_Sans_Bold.ttf",
                 "AvianoSansBlack": "kasim2026/fontlar/Aviano_Sans_Black.ttf"},
        "yer_tutucu_font": [], "buyuk": ["iddia", "ad", "fiyat"],
        "iddia_metni": "Son {n} Günün En Düşük Fiyatı",
    },
}


def tr_upper(s: str) -> str:
    return s.replace("i", "İ").replace("ı", "I").upper()


def fiyat_metni(n) -> str:
    return f"{int(round(float(n))):,}".replace(",", ".") + " TL"


# ---------------------------------------------------------------- PSD ölçüleri

def _rol(ad: str) -> str:
    a = tr_upper(ad)
    if "GÜNÜN" in a:
        return "iddia"
    if "TL" in a and any(c.isdigit() for c in a):
        return "fiyat"
    return "ad"


def olcum_oku(m: str, v: str) -> list[dict]:
    """Üç paketin farklı JSON şemalarını tek yapıya çevirir: [{artboard, rol, bbox, metin, parcalar[{metin, font, px,
    renk, tracking, alt_cizgi}]}]."""
    M = MARKA[m]
    d = json.loads((ROOT / "brands" / M["dir"] / "kasim2026" / M["olcum"][v]).read_text(encoding="utf-8"))
    kayitlar = d.get("yazilar") or d.get("yazi_katmanlari")
    out = []
    for y in kayitlar:
        parcalar = []
        for s in y.get("stiller") or y.get("stil") or y.get("stil_parcalari") or []:
            renk = (s.get("dolgu") or {}).get("hex") if isinstance(s.get("dolgu"), dict) else None
            renk = renk or s.get("renk_hex") or s.get("renk")
            parcalar.append({"metin": s["metin"].replace("\\n", "\n"), "font": s["font"],
                             "px": s.get("punto_px") or s.get("punto_etkin_px"), "renk": renk,
                             "tracking": s.get("tracking", 0), "alt_cizgi": bool(s.get("alt_cizgi"))})
        out.append({"artboard": y["artboard"], "katman": y["katman"], "rol": _rol(y["katman"]),
                    "bbox": y.get("bbox_artboard"), "metin": y["metin"].replace("\\n", "\n"), "parcalar": parcalar})
    return out


def katman_dosyalari(m: str, v: str, fmt: str):
    M = MARKA[m]
    d = ROOT / "brands" / M["dir"] / "kasim2026" / M["varyant"][v] / M["fmt"][fmt] / "katmanlar"
    return sorted(p for p in d.glob("*.png") if not p.stem.endswith("_tam"))


def _yazi_katmani_mi(p: Path) -> bool:
    s = p.stem.lower()
    if "tema" in s or "logo" in s or "alti_renk" in s:
        return False
    return True


def ink(a: np.ndarray, esik=40):
    ys, xs = np.where(a > esik)
    return (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1) if len(xs) else None


def satirlar(alfa: np.ndarray, esik=40, birles=0):
    """Yatay izdüşümle satır aralıkları [(y0, y1)]. 'birles' px'ten kısa boşluklar (Ü, Ş, İ noktaları) birleşir."""
    rows = (alfa > esik).any(1)
    out, y = [], 0
    H = len(rows)
    while y < H:
        if rows[y]:
            y0 = y
            while y < H and rows[y]:
                y += 1
            if out and y0 - out[-1][1] < birles:
                out[-1] = (out[-1][0], y)
            else:
                out.append((y0, y))
        y += 1
    return out


# ---------------------------------------------------------------- yazı çizimi

class Fontlar:
    def __init__(self, m):
        self.M, self.cache = MARKA[m], {}

    def get(self, ad, px):
        k = (ad, round(px * 4))
        if k not in self.cache:
            self.cache[k] = ImageFont.truetype(str(ROOT / "brands" / self.M["dir"] / self.M["font"][ad]), round(px * 4) / 4,
                                               layout_engine=ImageFont.Layout.RAQM)
        return self.cache[k]


def satir_ciz(W, H, metin, font, renk, tracking, x_merkez, taban):
    """Tek satır, ortalı (mürekkep merkezi x_merkez), taban çizgisi 'taban'. Tracking: em'in binde biri.
    Dönüş: RGBA katman, mürekkep kutusu, ilerleme kutusu (x0, x1)."""
    tr = tracking * font.size / 1000
    katman = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if not metin:
        return katman, None, None
    # harf harf çizim (tracking): kerning için çift genişliği getlength ile
    xs, x = [], 0.0
    for i, ch in enumerate(metin):
        xs.append(x)
        if i + 1 < len(metin):
            x += font.getlength(metin[i:i + 2]) - font.getlength(metin[i + 1]) + tr
    toplam = x + font.getlength(metin[-1])
    tmp = Image.new("L", (int(toplam + font.size * 2), int(font.size * 3)), 0)
    d = ImageDraw.Draw(tmp)
    ox, oy = font.size, font.size * 2
    for ch, cx in zip(metin, xs):
        d.text((ox + cx, oy), ch, font=font, fill=255, anchor="ls")
    a = np.asarray(tmp)
    b = ink(a, 10)
    if b is None:
        return katman, None, None
    mx = (b[0] + b[2]) / 2
    dx = round(x_merkez - mx)
    dy = round(taban - oy)
    renkli = Image.new("RGBA", tmp.size, renk)
    renkli.putalpha(tmp)
    katman.alpha_composite(renkli, (dx, dy)) if dx >= 0 and dy >= 0 else katman.paste(renkli, (dx, dy), renkli)
    ib = (b[0] + dx, b[1] + dy, b[2] + dx, b[3] + dy)
    return katman, ib, (ox + dx, ox + toplam + dx)


def hex2rgba(h, a=255):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (a,)


# ---------------------------------------------------------------- kalibrasyon ('kur')

def kalibre(m: str, v: str) -> dict:
    M = MARKA[m]
    F = Fontlar(m)
    olc = olcum_oku(m, v)
    spec = {"marka": m, "varyant": v, "ad": f"{M['onek']} · Kasım 2026 · {v}", "kaynak": "ajans PSD paketi (kasim2026)",
            "yer_tutucu_font": M["yer_tutucu_font"], "formatlar": {}}
    rapor = []
    for fmt, (W, H) in FORMATS.items():
        ab = M.get("artboard", M["fmt"])[fmt]
        yazilar = {}
        dosyalar = katman_dosyalari(m, v, fmt)
        for y in (o for o in olc if o["artboard"] == ab):
            # aynı rolde iki katman (Zen fiyat: kırmızı altı çizili kopya + üstteki): alt çizgili kopya ayrıca ölçülür
            p = min((f for f in dosyalar if _yazi_katmani_mi(f)), key=lambda f: _fark(f, y))
            alfa = np.asarray(Image.open(p).getchannel("A"))
            par = y["parcalar"]
            metin_satir = [s for s in y["metin"].rstrip("\n").split("\n")]
            if y["rol"] in M["buyuk"]:
                metin_satir = [tr_upper(x) for x in metin_satir]
            psd_sat = satirlar(alfa, birles=par[0]["px"] * 0.22)
            # alt çizgi bandı satır sayısından fazlaysa ayır
            alt = None
            if len(psd_sat) > len(metin_satir):
                alt = psd_sat[-1]
                psd_sat = psd_sat[:len(metin_satir)]
            elif any(pp["alt_cizgi"] for pp in par):
                # alt çizgi harflere yapışık: son satırın altındaki geniş, ince bant
                y0, y1 = psd_sat[-1]
                gen = (alfa[y0:y1] > 40).sum(1)
                tam = np.where(gen > 0.85 * gen.max())[0]
                if len(tam):
                    alt = (y0 + int(tam.min()), y0 + int(tam.max()) + 1)
            satir_kayit = []
            for i, ln in enumerate(metin_satir):
                pp = _satir_parcasi(par, i)
                font = F.get(pp["font"], pp["px"])
                metin = ln
                lay, ib, _ = satir_ciz(W, H, metin, font, (255, 255, 255, 255), pp["tracking"], W / 2, 500)
                y0, y1 = psd_sat[i]
                sub = alfa[y0:y1]
                pi = ink(sub)
                psd_ib = (pi[0], y0 + pi[1], pi[2], y0 + pi[3])
                # alt çizgi satırı mürekkebe karışmasın: alt bant varsa üstünü kullan
                if alt and alt[0] < psd_ib[3] and i == len(metin_satir) - 1:
                    s2 = alfa[y0:alt[0]]
                    pi = ink(s2)
                    psd_ib = (pi[0], y0 + pi[1], pi[2], y0 + pi[3])
                genislik_oran = (psd_ib[2] - psd_ib[0]) / max(1, ib[2] - ib[0])
                px = pp["px"]
                if 0.85 < genislik_oran < 1.15:
                    px = pp["px"] * genislik_oran  # Photoshop optik ölçek/kerning farkı
                    font = F.get(pp["font"], px)
                    lay, ib, _ = satir_ciz(W, H, metin, font, (255, 255, 255, 255), pp["tracking"], W / 2, 500)
                taban = 500 + (psd_ib[1] - ib[1])  # mürekkep üstü hizası → taban çizgisi
                satir_kayit.append({"font": pp["font"], "px": round(px, 2), "psd_px": pp["px"], "tracking": pp["tracking"],
                                    "renk": pp["renk"], "taban": taban, "x": round((psd_ib[0] + psd_ib[2]) / 2, 1),
                                    "genislik_orani": round(genislik_oran, 3)})
                rapor.append((m, v, fmt, y["rol"], i, round(genislik_oran, 3), pp["font"]))
            kayit = {"satirlar": satir_kayit, "bbox": y["bbox"]}
            if alt:
                # alt çizgi: tabana göre y aralığı, mürekkebe göre x payları (son satır)
                sx0, sx1 = _bant_x(alfa, alt)
                son = satir_kayit[-1]
                font = F.get(son["font"], son["px"])
                _, ib, _ = satir_ciz(W, H, metin_satir[-1], font, (255, 255, 255, 255), son["tracking"], son["x"], son["taban"])
                kayit["alt_cizgi"] = {"y0": alt[0] - son["taban"], "y1": alt[1] - son["taban"],
                                      "pad_l": sx0 - ib[0], "pad_r": sx1 - ib[2],
                                      "renk": y.get("_alt_renk") or son["renk"]}
            if y["rol"] in yazilar and "alt_cizgi" in kayit and "alt_cizgi" not in yazilar[y["rol"]]:
                yazilar[y["rol"]]["alt_cizgi"] = kayit["alt_cizgi"]  # Zen: kırmızı kopya → üsttekinin alt çizgisi
                continue
            if y["rol"] in yazilar and "alt_cizgi" in yazilar[y["rol"]] and "alt_cizgi" not in kayit:
                kayit["alt_cizgi"] = yazilar[y["rol"]]["alt_cizgi"]
            yazilar[y["rol"]] = kayit
        statik = [str(p.relative_to(ROOT / "brands" / M["dir"])) for p in dosyalar if not _yazi_katmani_mi(p)]
        spec["formatlar"][fmt] = {"boyut": [W, H], "statik": statik, "yazilar": yazilar,
                                  "kaydir": _guvenli_kaydirma(m, v, fmt, dosyalar, yazilar)}
    return spec, rapor


def _satir_parcasi(par, i):
    """i. satırın ilk karakterini içeren stil parçası (Zen A: 1. satır Regular, 2. satır SemiBold)."""
    tum = "".join(p["metin"] for p in par)
    bas = 0
    for _ in range(i):
        bas = tum.index("\n", bas) + 1
    n = 0
    for p in par:
        if bas < n + len(p["metin"]):
            return p
        n += len(p["metin"])
    return par[-1]


def _fark(f: Path, y):
    """Katman PNG ↔ ölçüm kaydı: mürekkep kutusu ile kayıt bbox'ı arasındaki toplam fark (en küçüğü eşleşir)."""
    b = ink(np.asarray(Image.open(f).getchannel("A")), 8)
    return 1e9 if b is None else sum(abs(p - q) for p, q in zip(b, y["bbox"]))


def _bant_x(alfa, bant):
    sub = alfa[bant[0]:bant[1]]
    cols = np.where((sub > 40).any(0))[0]
    return int(cols.min()), int(cols.max()) + 1


def _guvenli_kaydirma(m, v, fmt, dosyalar, yazilar):
    """9:16 güvenli alanı (üst 270, alt 1248): taşan statik katman/yazıya en az dy."""
    if fmt not in ("9x16", "9x16_story"):
        return {}
    ust, alt = GUVENLI[fmt][1], GUVENLI[fmt][3]
    k = {}
    for p in dosyalar:
        if _yazi_katmani_mi(p) and "logo" not in p.stem.lower():
            continue
        if "logo" not in p.stem.lower():
            continue
        b = ink(np.asarray(Image.open(p).getchannel("A")), 8)
        if b and b[3] > alt:
            k[p.name] = alt - b[3]
    for rol, y in yazilar.items():
        b = y["bbox"]
        if b[1] < ust:
            k["yazi:" + rol] = ust - b[1]
    if fmt == "9x16_story":
        # Story: alttaki yazı bloğu (bant, ad, fiyat, logo) güvenli alanın altına yaslanır (3 Ara 2026, Sahip:
        # yazılar yukarıda kalıyordu). Üstteki öğeler (B'de üst iddia) yerinde kalır.
        H = FORMATS[fmt][1]
        blok, alt_uc = [], 0
        for p in dosyalar:
            b = ink(np.asarray(Image.open(p).getchannel("A")), 8)
            if not b or b[1] < H * 0.3:
                continue
            blok.append(p.name)
            if b[3] < H - 5:  # tam boy panel/zemin katmanları alt ucu belirlemez
                alt_uc = max(alt_uc, b[3] + k.get(p.name, 0))
        for rol, y in yazilar.items():
            b = y["bbox"]
            if b[1] < H * 0.3:
                continue
            blok.append("yazi:" + rol)
            alt_uc = max(alt_uc, b[3] + k.get("yazi:" + rol, 0))
        dy = int(alt - 12 - alt_uc) if alt_uc else 0
        if dy > 0:
            for n in blok:
                k[n] = k.get(n, 0) + dy
    return k


# ---------------------------------------------------------------- katman (overlay) çizimi

def ad_satirlari(m, ad: str, n: int) -> list[str]:
    if n == 1:
        return [ad]
    w = ad.split()
    if "Karat" in w:
        i = w.index("Karat") + 1
    elif "ct" in w:
        i = w.index("ct") + 1
    else:
        i = 1
    return [" ".join(w[:i]), " ".join(w[i:])] if i < len(w) else [ad]


def iddia_metni(m, kod: str) -> str:
    n = {"son90": 90, "son30": 30, "son10": 10}[kod]
    return MARKA[m]["iddia_metni"].format(n=n)


def rozet_katmani(spec, fmt, data, base) -> Image.Image | None:
    """Kampanya rozeti (ör. Zen 'Yeni Yıl Zensiz Olmaz'): brands/<marka>/kampanya/<rozet>/rozet_<fmt>.png,
    tuval boyunda, kendi konumunda. 4 Ara 2026 Yeni Yıl işlerinden alındı (Sahip onaylı yerleşim)."""
    r = data.get("rozet")
    if not r:
        return None
    p = base / "kampanya" / r / f"rozet_{spec.get('varyant', '')}_{fmt}.png"  # varyanta özel (Zen B 9:16)
    if not p.exists():
        p = base / "kampanya" / r / f"rozet_{fmt}.png"
    if not p.exists():
        sys.exit(f"rozet dosyası yok: {p}")
    return Image.open(p).convert("RGBA")


ESKI_FIYAT = {"yeni": 1.17, "eski": 0.61, "ara": 0.57, "cizgi": 0.06}  # 4 Ara 2026 Yeni Yıl fiyat satırı (px oranları)


def _fiyat_cizili(out, F, s, Y, data, dy, W, H):
    """Üstü çizili eski fiyat (solda, küçük) + büyük yeni fiyat (sağda, altı çizili); grup şablon x'inde ortalı."""
    yeni_px, eski_px = s["px"] * ESKI_FIYAT["yeni"], s["px"] * ESKI_FIYAT["eski"]
    fy, fe = F.get(s["font"], yeni_px), F.get(s["font"], eski_px)
    ty, te = fiyat_metni(data["price"]), fiyat_metni(data["eski_fiyat"])
    acik = sum(hex2rgba(s["renk"])[:3]) > 380
    eski_renk = hex2rgba("#BCBCBC" if acik else "#4A443E")
    ara = s["px"] * ESKI_FIYAT["ara"]
    taban = s["taban"] + dy
    _, ib_y, _ = satir_ciz(W, H, ty, fy, hex2rgba(s["renk"]), s["tracking"], W / 2, taban)
    _, ib_e, _ = satir_ciz(W, H, te, fe, eski_renk, s["tracking"], W / 2, taban)
    wy, we = ib_y[2] - ib_y[0], ib_e[2] - ib_e[0]
    x0 = s["x"] - (we + ara + wy) / 2
    lay_e, ib_e, _ = satir_ciz(W, H, te, fe, eski_renk, s["tracking"], x0 + we / 2, taban)
    lay_y, ib_y, _ = satir_ciz(W, H, ty, fy, hex2rgba(s["renk"]), s["tracking"], x0 + we + ara + wy / 2, taban)
    d = ImageDraw.Draw(out)
    if Y.get("alt_cizgi"):
        u, k = Y["alt_cizgi"], ESKI_FIYAT["yeni"]
        d.rectangle([ib_y[0] + u["pad_l"] * k, taban + u["y0"] * k, ib_y[2] + u["pad_r"] * k - 1, taban + u["y1"] * k - 1],
                    fill=hex2rgba(u["renk"]))
    out.alpha_composite(lay_y)
    out.alpha_composite(lay_e)
    t = max(3, round(s["px"] * ESKI_FIYAT["cizgi"]))
    yc = (ib_e[1] + ib_e[3]) / 2
    d.rectangle([ib_e[0], yc - t / 2, ib_e[2], yc + t / 2 - 1], fill=hex2rgba("#C10230"))
    return ib_e[0], ib_y[2]


def katman(spec: dict, fmt: str, data: dict, base: Path, rozet: bool = True) -> tuple[Image.Image, list]:
    m = spec["marka"]
    F = Fontlar(m)
    S = spec["formatlar"][fmt]
    W, H = S["boyut"]
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    uyari = []
    for rel in S["statik"]:
        im = Image.open(base / rel).convert("RGBA")
        dy = S["kaydir"].get(Path(rel).name, 0)
        if dy:
            sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            sh.paste(im, (0, dy))
            im = sh
        out.alpha_composite(im)
    rz = rozet_katmani(spec, fmt, data, base) if rozet else None
    if rz is not None:
        out.alpha_composite(rz)
    iddia = data["iddia_metni"] if data["iddia"] == "ozel" else iddia_metni(m, data["iddia"])
    metinler = {"iddia": iddia, "fiyat": fiyat_metni(data["price"])}
    cizili = (data.get("fiyat_satiri") == "eski_cizili_yeni_buyuk" and data.get("eski_fiyat")
              and data["eski_fiyat"] > data["price"])
    for rol, Y in S["yazilar"].items():
        sat = Y["satirlar"]
        if rol == "ad":
            lines = ad_satirlari(m, data["urun"], len(sat))
            if len(lines) < len(sat):  # tek kelimelik ad: ortadaki satıra
                sat = [sat[-1]]
        else:
            lines = [metinler[rol]]
        if rol in MARKA[m]["buyuk"]:
            lines = [tr_upper(x) for x in lines]
        dy = S["kaydir"].get("yazi:" + rol, 0)
        maxw = GUVENLI[fmt][2] - GUVENLI[fmt][0] - 20
        if rol == "fiyat" and cizili:
            xa, xb = _fiyat_cizili(out, F, sat[0], Y, data, dy, W, H)
            if xa < GUVENLI[fmt][0] or xb > GUVENLI[fmt][2]:
                uyari.append(f"{fmt} fiyat satırı güvenli alan dışı ({round(xa)}-{round(xb)})")
            continue
        for i, (ln, s) in enumerate(zip(lines, sat)):
            px = s["px"]
            font = F.get(s["font"], px)
            renk = hex2rgba(s["renk"])
            while True:
                lay, ib, adv = satir_ciz(W, H, ln, font, renk, s["tracking"], s["x"], s["taban"] + dy)
                if ib is None or ib[2] - ib[0] <= maxw or px < s["px"] * 0.7:
                    break
                px *= 0.97
                font = F.get(s["font"], px)
            if px < s["px"]:
                uyari.append(f"{fmt} {rol}: uzun metin, punto {s['px']} → {round(px, 1)}")
            if i == len(lines) - 1 and Y.get("alt_cizgi"):
                u = Y["alt_cizgi"]
                k = px / s["px"]
                ImageDraw.Draw(out).rectangle([ib[0] + u["pad_l"] * k, s["taban"] + dy + u["y0"] * k,
                                               ib[2] + u["pad_r"] * k - 1, s["taban"] + dy + u["y1"] * k - 1],
                                              fill=hex2rgba(u["renk"]))
            out.alpha_composite(lay)
    return out, uyari


def yazi_kutulari(spec, fmt, data, base, rozet=True):
    """Ürünün kaçınacağı sabit öğe maskesi (katman alfa)."""
    lay, _ = katman(spec, fmt, data, base, rozet)
    return np.asarray(lay.getchannel("A")) > 20


# ---------------------------------------------------------------- sahne (önizleme: kesim + marka zemini)

def ufuk(im: Image.Image) -> float:
    """Zeminin ufuk çizgisi (zemin/arka geçişindeki en parlak satır), görsel yüksekliğine oran."""
    a = np.asarray(im.convert("L")).astype(np.float32)
    r = a[:, a.shape[1] // 3: 2 * a.shape[1] // 3].mean(1)
    return float(r.argmax()) / len(r)


def zemin(spec, fmt, base: Path, hedef_y: float | None = None) -> Image.Image:
    """Marka zemini, kapla-kırp. hedef_y verilirse ufuk çizgisi o satıra gelir (ürün zemine oturur)."""
    W, H = FORMATS[fmt]
    z = MARKA[spec["marka"]]["zemin"][spec["varyant"]]
    if z.startswith("#"):
        return Image.new("RGB", (W, H), hex2rgba(z)[:3])
    src = Image.open(base / "kasim2026" / z).convert("RGB")
    u = ufuk(src)
    k = max(W / src.width, H / src.height)
    for _ in range(12):
        ih = src.height * k
        y = u * ih - (hedef_y if hedef_y is not None else u * H)
        if 0 <= y <= ih - H or hedef_y is None:
            break
        k *= 1.06
    im = src.resize((math.ceil(src.width * k), math.ceil(src.height * k)), Image.LANCZOS)
    y = int(min(max(0, round(u * im.height - (hedef_y if hedef_y is not None else u * H))), im.height - H))
    x = (im.width - W) // 2
    return im.crop((x, y, x + W, y + H))


def urun_alani(spec, fmt, data, base):
    """Ürün kutusu: üstte güvenli kenar (+ B'de üst iddia altı), altta ilk sabit öğe; ikisine de NEFES px."""
    W, H = FORMATS[fmt]
    maske = yazi_kutulari(spec, fmt, data, base, rozet=False)  # rozet hedef_alan'da ayrıca
    S = spec["formatlar"][fmt]
    gx0, gy0, gx1, gy1 = GUVENLI[fmt]
    rows = maske[:, 200:880].any(1)
    ust = gy0 + 20
    iddia = S["yazilar"].get("iddia")
    iddia_ust = iddia and iddia["bbox"][1] < H * 0.3
    if iddia_ust:
        b = iddia["bbox"]
        ust = b[3] + S["kaydir"].get("yazi:iddia", 0) + NEFES
    ys = np.where(rows[int(ust):])[0]
    alt = int(ust) + int(ys.min()) - NEFES if len(ys) else gy1 - NEFES
    return {"x0": gx0 + 40, "x1": gx1 - 40, "ust": int(ust), "alt": alt}


YAN_PAY = 24  # ürün ile güvenli alan yan kenarı arası
ROZET_PAY = 50  # ürün ile kampanya rozeti arası
# ürün yüksekliği alan yüksekliğinin en çok bu oranı (3 Ara 2026, Sahip: yüzükler tepeye dayanmasın, Zen bileklikteki
# gibi üstünde ve altında hava kalsın). Genişlikle sınırlanan ürünlerde (bileklik) etkisi yok.
DIKEY_DOLULUK = 0.80


def hedef_alan(spec, fmt, data, base, bos=None):
    """Ürünün sığacağı en büyük kutu: yanlarda güvenli alan - YAN_PAY, üstte güvenli kenar,
    altta ilk sabit öğe - max(NEFES, bos). bos: ajans görünümündeki ürün altı-banda boşluk (yansıma payı)."""
    A = urun_alani(spec, fmt, data, base)
    gx0, _, gx1, _ = GUVENLI[fmt]
    alt = A["alt"] - max(0, (bos or NEFES) - NEFES)
    kutu = {"x0": gx0 + YAN_PAY, "x1": gx1 - YAN_PAY, "ust": A["ust"], "alt": alt, "alt_sabit": A["alt"]}
    rz = rozet_katmani(spec, fmt, data, base)
    if rz is not None and data.get("_oran"):
        # rozetten en az ROZET_PAY: ya altına in (tam genişlik) ya simetrik daralt; ürün oranına göre büyük ölçeği seç
        bx0, by0, bx1, by1 = rz.getbbox()
        W = FORMATS[fmt][0]
        asagi = dict(kutu, ust=max(kutu["ust"], by1 + ROZET_PAY))
        yan_x0 = max(kutu["x0"], bx1 + ROZET_PAY)
        yana = dict(kutu, x0=yan_x0, x1=min(kutu["x1"], W - yan_x0))
        r = data["_oran"]  # ürün w/h
        def k(b): return min((b["x1"] - b["x0"]) / r, (b["alt"] - b["ust"]) * DIKEY_DOLULUK)
        kutu = asagi if k(asagi) >= k(yana) else yana
    return kutu


def sigdir(alan, w, h, olcek=1.0):
    """En büyük ölçek + simetrik konum: yatayda tuval ortası, dikeyde alanın ortası.
    Dönüş: k, (x0, y0) ürün kutusunun sol üstü."""
    W = alan.get("W", 1080)
    k = min((alan["x1"] - alan["x0"]) / w, (alan["alt"] - alan["ust"]) * DIKEY_DOLULUK / h) * olcek
    x0 = W / 2 - w * k / 2
    y0 = (alan["ust"] + alan["alt"]) / 2 - h * k / 2
    y0 = min(y0, alan["alt"] - h * k)  # ölçek >1 istenirse alt sınırı aşmasın
    return k, (x0, y0)


def yerlestir(spec, fmt, data, base, cut: Image.Image, olcek=1.0):
    W, H = FORMATS[fmt]
    bos = data.get("bosluk") or (80 if spec.get("varyant") == "A" else 130)  # ajans görünümü: ürün altı yansıma payı
    cut = cut.crop(cut.getbbox())
    data.setdefault("_oran", cut.width / cut.height)
    A = hedef_alan(spec, fmt, data, base, bos)
    A["W"] = W
    k, (x0, y0) = sigdir(A, cut.width, cut.height, olcek)
    pw, ph = round(cut.width * k), round(cut.height * k)
    c = cut.resize((pw, ph), Image.LANCZOS)
    return c, (round(x0), round(y0), pw, ph), A


def sahne_kesim(spec, fmt, data, base, cut: Image.Image) -> tuple[Image.Image, tuple]:
    import cv2
    c, (px, py, pw, ph), A = yerlestir(spec, fmt, data, base, cut, data.get("olcek", 1.0))
    bg = zemin(spec, fmt, base, hedef_y=py + ph * 0.62).convert("RGBA")
    W, H = FORMATS[fmt]
    # yansıma: ürünün aynası, temas noktasında belirgin, aşağı doğru sönümlenir (ajans istemi: görünür yansıma)
    ref = c.transpose(Image.FLIP_TOP_BOTTOM)
    ra = np.asarray(ref).astype(np.float32)
    g = np.clip(1 - np.arange(ph) / (ph * 0.45), 0, 1) ** 1.6 * 0.42
    ra[..., 3] *= g[:, None]
    ref = Image.fromarray(ra.astype(np.uint8))
    bg.alpha_composite(ref, (px, py + ph - max(2, ph // 60)))
    # temas gölgesi
    al = np.asarray(c.getchannel("A")).astype(np.float32) / 255
    sh = np.zeros((H, W), np.float32)
    alt_satir = al[-max(3, ph // 25):].max(0)
    sh[py + ph - 6:py + ph + 6, px:px + pw] = alt_satir[None, :] * 0.5
    sh = cv2.GaussianBlur(sh, (0, 0), 9)
    b = np.asarray(bg).astype(np.float32)
    b[..., :3] *= (1 - sh[..., None] * 0.6)
    bg = Image.fromarray(np.clip(b, 0, 255).astype(np.uint8))
    bg.alpha_composite(c, (px, py))
    return bg.convert("RGB"), (px, py, pw, ph)


# ---------------------------------------------------------------- üretim

def kontrol(spec, fmt, data, base, urun_maske: np.ndarray):
    """Nefes payı ve güvenli alan: ürün maskesinin sabit öğelere en kısa uzaklığı."""
    from scipy import ndimage
    sabit = yazi_kutulari(spec, fmt, data, base)
    # zemin bandı/paneli (tam genişlik) sabit öğe sayılır ama ürün yalnız üstünde: dt ile ölç
    dt = ndimage.distance_transform_edt(~sabit)
    d = float(dt[urun_maske].min()) if urun_maske.any() else 999
    ys, xs = np.where(urun_maske)
    gx0, gy0, gx1, gy1 = GUVENLI[fmt]
    icinde = bool(xs.min() >= gx0 and xs.max() < gx1 and ys.min() >= gy0 and ys.max() < gy1)
    # simetri ve doluluk: ürün kutusunun tuval ortasına sapması, kullanılabilir alanı ne kadar doldurduğu
    W, H = FORMATS[fmt]
    A = hedef_alan(spec, fmt, data, base, data.get("bosluk") or (80 if spec.get("varyant") == "A" else 130))
    sapma = (xs.min() + xs.max() + 1) / 2 - W / 2
    dikey = (ys.min() + ys.max() + 1) / 2 - (A["ust"] + A["alt"]) / 2
    dol = max((xs.max() + 1 - xs.min()) / (A["x1"] - A["x0"]), (ys.max() + 1 - ys.min()) / ((A["alt"] - A["ust"]) * DIKEY_DOLULUK))
    sorun = []
    if d < NEFES: sorun.append(f"nefes {round(d)} < {NEFES}")
    if not icinde: sorun.append("güvenli alan dışı")
    if abs(sapma) > 8: sorun.append(f"yatay sapma {round(sapma)} px")
    if dol < 0.85: sorun.append(f"doluluk %{round(dol * 100)}")
    return {"bosluk_px": round(d, 1), "guvenli_alan": icinde, "yatay_sapma_px": round(float(sapma), 1),
            "dikey_sapma_px": round(float(dikey), 1), "doluluk": round(float(dol), 3),
            "uygun": not sorun, "sorun": sorun}


def video(statik_sahne: Image.Image, lay: Image.Image, noktalar, out: Path, ses: Path | None, seconds=10, fps=30):
    from is_isle import isilti_takvimi
    from sahne import yildiz_isilti
    W, H = statik_sahne.size
    base = np.asarray(statik_sahne.convert("RGB")).astype(np.float32)
    la = np.asarray(lay).astype(np.float32)
    a = la[..., 3:4] / 255
    yy, xx = np.mgrid[0:H, 0:W]
    pts = []
    for cx, cy, s, cap in noktalar:
        s = max(6, round(s))
        r = max(2.0, cap / 2)
        x0, y0, x1, y1 = max(0, int(cx - 2 * r)), max(0, int(cy - 2 * r)), min(W, int(cx + 2 * r) + 1), min(H, int(cy + 2 * r) + 1)
        disk = np.exp(-(((xx[y0:y1, x0:x1] - cx) ** 2 + (yy[y0:y1, x0:x1] - cy) ** 2) / (2 * (r / 1.6) ** 2))).astype(np.float32)
        pts.append((round(cx - s / 2), round(cy - s / 2), yildiz_isilti(s), (x0, y0, disk)))
    takvim = isilti_takvimi(len(pts), seconds)
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-"]
    filt = "[0:v]setsar=1,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[v]"
    maps = ["-map", "[v]"]
    if ses and ses.exists():
        cmd += ["-i", str(ses)]
        filt += f";[1:a]atrim=0:{seconds},afade=t=out:st={seconds - 1}:d=1,asetpts=N/SR/TB[a]"
        maps += ["-map", "[a]", "-c:a", "aac", "-b:a", "192k"]
    g = int(seconds * fps) + 1
    cmd += ["-filter_complex", filt, *maps, "-t", str(seconds), "-r", str(fps), "-c:v", "libx264", "-preset", "slow",
            "-crf", "16", "-g", str(g), "-keyint_min", str(g), "-sc_threshold", "0", "-pix_fmt", "yuv420p",
            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
            "-movflags", "+faststart", str(out)]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(int(seconds * fps)):
        t = i / fps
        fr = base.copy()
        for (x0, y0, al, (dx0, dy0, disk)), guc in zip(pts, (f(t) for f in takvim)):
            if guc < 0.004:
                continue
            dh, dw = disk.shape
            reg = fr[dy0:dy0 + dh, dx0:dx0 + dw]
            reg += (255 - reg) * (0.45 * guc * disk)[..., None]
            h, w = al.shape
            xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
            aa = al[ya - y0:yb - y0, xa - x0:xb - x0, None] * guc
            fr[ya:yb, xa:xb] = fr[ya:yb, xa:xb] * (1 - aa) + 255 * aa
        fr = fr * (1 - a) + la[..., :3] * a
        ff.stdin.write(np.clip(fr, 0, 255).astype(np.uint8).tobytes())
    ff.stdin.close()
    if ff.wait() != 0:
        raise RuntimeError("ffmpeg hatası")


def uret(a):
    from sahne import otomatik_isilti, yildiz_isilti
    M = MARKA[a.marka]
    base = ROOT / "brands" / M["dir"]
    if not a.kilidi_yoksay:  # 9 Ara 2026: Zen Kasım 2026 kilitli (kasim2026_kilit.py)
        from kasim2026_kilit import kontrol_et
        fark = kontrol_et(a.marka)
        if fark:
            sys.exit(f"{a.marka} Kasım 2026 kilitli; görünümü belirleyen dosyalar değişmiş: {fark[:6]}"
                     f"{' …' if len(fark) > 6 else ''}\nÖnce: python3 kasim2026_kilit.py dogrula --marka {a.marka} --imzala")
    spec = json.loads((base / "kasim2026" / f"sablon_{a.varyant}.json").read_text(encoding="utf-8"))
    data = json.loads(Path(a.data).read_text(encoding="utf-8"))
    if data.get("iddia") not in ("son90", "son30", "son10", "ozel"):
        sys.exit("is.json 'iddia' zorunlu: son90 | son30 | son10 | ozel (+ iddia_metni)")
    if data["iddia"] == "ozel" and not data.get("iddia_metni"):
        sys.exit("iddia 'ozel' ise iddia_metni zorunlu")
    out = Path(a.cikti)
    out.mkdir(parents=True, exist_ok=True)
    cut = Image.open(a.kesim).convert("RGBA") if a.kesim else None
    if cut:
        bb = cut.getbbox()
        cut = cut.crop(bb)
        g_ham = data.get("isilti") or otomatik_isilti(cut)
    if a.sahne:
        um0 = json.loads((Path(a.sahne) / "sahne.json").read_text(encoding="utf-8"))["urun_master"]
        data["_oran"] = um0[2] / um0[3]
    elif cut:
        data["_oran"] = cut.width / cut.height
    manifest = {"sablon": spec["ad"], "ad": a.ad, "cikti": [], "kontrol": {}}
    for fmt in FORMATS:
        lay, uyari = katman(spec, fmt, data, base)
        if a.sahne:
            sd = Path(a.sahne)
            sc = Image.open(sd / f"{fmt}.png").convert("RGB")
            sj = json.loads((sd / "sahne.json").read_text(encoding="utf-8"))["formatlar"][fmt]
            kut = sj["urun_kutusu"]
            um = np.asarray(Image.open(sd / f"{fmt}_maske.png")) > 127
            noktalar = [(kut[0] + fx * kut[2], kut[1] + fy * kut[3], s, s * 0.4) for fx, fy, s in sj["isilti"]]
        else:
            sc, kut = sahne_kesim(spec, fmt, data, base, cut)
            px, py, pw, ph = kut
            um = np.zeros((FORMATS[fmt][1], FORMATS[fmt][0]), bool)
            ca = np.asarray(cut.resize((pw, ph)).getchannel("A")) > 60
            um[py:py + ph, px:px + pw] = ca
            k = pw / cut.width
            noktalar = [(px + fx * pw, py + fy * ph, s * k * 1.0, s * k * 0.4) for fx, fy, s in g_ham]
        kt = kontrol(spec, fmt, data, base, um)
        st = sc.convert("RGBA")
        if noktalar:  # statikte ana taşta yarım boy tek yıldız
            cx, cy, s, _ = noktalar[0]
            s = max(6, round(s * 0.55))
            gl = Image.new("RGBA", (s, s), (255, 255, 255, 0))
            gl.putalpha(Image.fromarray((yildiz_isilti(s) * 0.85 * 255).astype(np.uint8)))
            st.alpha_composite(gl, (round(cx - s / 2), round(cy - s / 2)))
        st.alpha_composite(lay)
        p = out / f"{a.ad}_{fmt}.png"
        st.convert("RGB").save(p)
        manifest["cikti"].append({"format": fmt, "tur": "statik", "dosya": p.name, "uyari": uyari})
        manifest["kontrol"][fmt] = kt
        if a.video:
            v = out / f"{a.ad}_{fmt}.mp4"
            video(sc, lay, noktalar, v, base / M["ses"])
            manifest["cikti"].append({"format": fmt, "tur": "video", "dosya": v.name})
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(manifest["kontrol"], ensure_ascii=False), [c["uyari"] for c in manifest["cikti"] if c.get("uyari")])


def kur(_a):
    tum = []
    for m in MARKA:
        for v in ("A", "B"):
            spec, rapor = kalibre(m, v)
            p = ROOT / "brands" / MARKA[m]["dir"] / "kasim2026" / f"sablon_{v}.json"
            p.write_text(json.dumps(spec, ensure_ascii=False, indent=1), encoding="utf-8")
            tum += rapor
            print(p.relative_to(ROOT), {f: spec["formatlar"][f]["kaydir"] for f in FORMATS if spec["formatlar"][f]["kaydir"]})
    for r in tum:
        if abs(r[5] - 1) > 0.02:
            print("genişlik sapması:", r)


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("kur")
    u = sp.add_parser("uret")
    u.add_argument("--marka", required=True, choices=list(MARKA))
    u.add_argument("--varyant", required=True, choices=["A", "B"])
    u.add_argument("--data", required=True)
    u.add_argument("--sahne")
    u.add_argument("--kesim")
    u.add_argument("--cikti", required=True)
    u.add_argument("--ad", required=True)
    u.add_argument("--video", action="store_true")
    u.add_argument("--kilidi-yoksay", dest="kilidi_yoksay", action="store_true", help="yalnız kasim2026_kilit.py kullanır")
    a = ap.parse_args()
    if a.cmd == "kur":
        kur(a)
    else:
        if not (a.sahne or a.kesim):
            ap.error("--sahne veya --kesim gerekli")
        uret(a)


if __name__ == "__main__":
    main()
