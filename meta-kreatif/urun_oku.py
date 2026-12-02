#!/usr/bin/env python3
"""Ürün linkinden kreatif verisi (Diamond Generator akışı; Sahip, 17 Eki 2026: "ben sana sadece ürün url atıcam sen
oradan içerikleri scrape edip hero kreatifi haline getir").

Marka alan adından: zenpirlanta.com -> zen, ddiamond.com.tr -> dd, bluediamond.com.tr -> bd.
Zen ve DD sayfaları doğrudan okunur. BD bu ortamdan 403 verir: sayfa tarayıcıda açılıp HTML'i kaydedilir, --html ile verilir.
Okunanlar: başlık (h1), ürün kodu (sku), güncel fiyat (schema.org Offer), eski fiyat (fiyat bloğundaki üstü çizili
fiyat; yoksa boş), ürün görselleri (koda ait tam boy dosyalar). Görseller urunler/<kod>/packshot/ altına iner.

  python urun_oku.py <url> [--html sayfa.html] [--indirme-yok]  ->  stdout JSON + brands/<marka>/urunler/<kod>/is_yuzuk/urun.json
"""
from __future__ import annotations

import argparse
import html as H
import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).parent
MARKA = {"zenpirlanta.com": ("zen", "zen-pirlanta", "Zen Pırlanta", "ZEN"),
         "ddiamond.com.tr": ("dd", "d-diamond", "D Diamond", "DD"),
         "bluediamond.com.tr": ("bd", "blue-diamond", "Blue Diamond", "BD")}
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36"


def marka_bul(url: str):
    host = (urlparse(url).hostname or "").lower()
    for alan, m in MARKA.items():
        if host == alan or host.endswith("." + alan):
            return m
    raise SystemExit(f"Tanınmayan alan adı: {host} (zenpirlanta.com, ddiamond.com.tr, bluediamond.com.tr)")


def indir(url: str, hedef: Path | None = None) -> bytes:
    cmd = ["curl", "-sS", "-L", "-m", "60", "-A", UA, "--fail", url]
    if hedef:
        cmd[1:1] = ["-o", str(hedef)]
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode:
        raise RuntimeError(f"indirilemedi ({r.returncode}): {url} {r.stderr.decode(errors='ignore')[:200]}")
    return r.stdout


def tl(s: str | None) -> int | None:
    if not s:
        return None
    d = re.sub(r"[^\d,]", "", s).split(",")[0]
    return int(d) if d else None


def oku(url: str, sayfa: str) -> dict:
    kisa, klasor, ad, onek = marka_bul(url)
    urun = None
    for m in re.finditer(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', sayfa, re.S):
        try:
            j = json.loads(m.group(1))
        except json.JSONDecodeError:
            continue
        for x in (j if isinstance(j, list) else [j]):
            if isinstance(x, dict) and x.get("@type") == "Product":
                urun = x
    h1 = re.search(r"<h1[^>]*>(.*?)</h1>", sayfa, re.S)
    baslik = H.unescape(re.sub(r"<[^>]+>|\s+", " ", h1.group(1)).strip()) if h1 else (urun or {}).get("name", "")
    sku = str((urun or {}).get("sku") or "")
    # Zen'de sku varyant kodu -> koddan URL; BD'de URL sayfa numarası (2000…) -> kod sku'nun başı (9500…)
    sku_kod = re.sub(r"\D.*$", "", sku)
    url_kod = (re.findall(r"(\d{8,})", urlparse(url).path) or [""])[-1]
    kod = (sku_kod or url_kod) if kisa == "bd" else (url_kod or sku_kod)
    teklif = (urun or {}).get("offers") or {}
    if isinstance(teklif, list):
        teklif = teklif[0] if teklif else {}
    fiyat = tl(str(teklif.get("price", ""))) if teklif else None
    # eski fiyat: ürün başlığından sonraki ilk üstü çizili fiyat (öneri kartlarındakiler daha aşağıda)
    bas = h1.end() if h1 else 0
    eski = None
    m = re.search(r'class="[^"]*\b(?:old_price2|old-price|pdxu-top-old|old_price|id-eski)\b[^"]*"[^>]*>\s*([\d.]+(?:,\d+)?)\s*TL',
                  sayfa[bas:bas + 60000])
    if m:
        eski = tl(m.group(1))
        if fiyat and eski and eski <= fiyat:
            eski = None
    # görseller: koda ait tam boy dosyalar (mnresize küçükleri değil), dosya adına göre tekil
    gor = {}
    for u in re.findall(r'(https?://[^"\'\s>]*?/resim/urun(?:_yeni)?/[^"\'\s>]*?' + re.escape(kod) + r'[^"\'\s>]*?\.(?:jpg|jpeg|png|webp))', sayfa):
        if "/mnresize/" in u:
            u = re.sub(r"/mnresize/\d+/\d+/", "/", u)
        gor.setdefault(u.rsplit("/", 1)[-1], u)
    return {"marka": kisa, "marka_klasor": klasor, "marka_ad": ad, "onek": onek, "url": url, "kod": kod, "sku": sku,
            "baslik": baslik, "fiyat": fiyat, "eski_fiyat": eski, "gorseller": list(gor.values())}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("--html", help="tarayıcıdan kaydedilmiş sayfa (BD)")
    ap.add_argument("--indirme-yok", action="store_true")
    a = ap.parse_args()
    sayfa = Path(a.html).read_text(encoding="utf-8", errors="ignore") if a.html else indir(a.url).decode("utf-8", "ignore")
    d = oku(a.url, sayfa)
    if not d["kod"]:
        raise SystemExit("Ürün kodu bulunamadı")
    U = ROOT / "brands" / d["marka_klasor"] / "urunler" / d["kod"]
    (U / "is_yuzuk").mkdir(parents=True, exist_ok=True)
    if not a.indirme_yok:
        P = U / "packshot"
        P.mkdir(exist_ok=True)
        yerel = []
        for u in d["gorseller"]:
            f = P / u.rsplit("/", 1)[-1]
            try:
                if not f.exists():
                    indir(u, f)
                yerel.append(str(f.relative_to(ROOT)))
            except RuntimeError as e:
                print(e, file=sys.stderr)
        d["packshot"] = yerel
    (U / "is_yuzuk" / "urun.json").write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(d, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
