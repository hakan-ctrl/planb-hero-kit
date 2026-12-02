#!/usr/bin/env python3
"""İş çıktılarını tek ZIP'te toplar (Sahip, 17 Eki 2026: "tüm boyutları statik ve video olarak dosyala ve ziple.
tek tıkla indirebileyim").
Yapı: <ONEK>_<kod>/statik/<ONEK>_<kod>_<fmt>.png, <ONEK>_<kod>/video/<ONEK>_<kod>_<fmt>.mp4 (fmt: 1x1, 4x5, 9x16 [Reels], 9x16_story).
Pano ve ara kayıtlar (_*.mp4) alınmaz.
  python paketle.py --cikti <is_isle çıktı klasörü> --ad <is_isle --ad> --onek ZEN --kod 3001692055 [--zip yol]
  -> zip yolu + yeniden adlandırılmış dosyaların listesi (JSON)"""
import argparse
import json
import zipfile
from pathlib import Path

FORMATS = ("1x1", "4x5", "9x16", "9x16_story")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cikti", required=True)
    ap.add_argument("--ad", required=True)
    ap.add_argument("--onek", required=True)
    ap.add_argument("--kod", required=True)
    ap.add_argument("--zip")
    a = ap.parse_args()
    src = Path(a.cikti)
    kok = f"{a.onek}_{a.kod}"
    dosyalar = []
    for tur, uz, alt in (("statik", "png", "statik"), ("video", "mp4", "video")):
        for f in FORMATS:
            p = src / f"{a.ad}_{f}.{uz}"
            if p.exists():
                dosyalar.append({"tur": tur, "format": f, "kaynak": str(p), "ad": f"{kok}_{f}.{uz}", "yol": f"{kok}/{alt}/{kok}_{f}.{uz}"})
    eksik = [f"{t}:{f}" for t in ("statik", "video") for f in FORMATS
             if not any(d["tur"] == t and d["format"] == f for d in dosyalar)]
    z = Path(a.zip or src / f"{kok}.zip")
    with zipfile.ZipFile(z, "w", compression=zipfile.ZIP_STORED) as zf:  # png/mp4 zaten sıkıştırılmış
        for d in dosyalar:
            zf.write(d["kaynak"], d["yol"])
    print(json.dumps({"zip": str(z), "boyut_mb": round(z.stat().st_size / 1e6, 1), "dosyalar": dosyalar, "eksik": eksik},
                     ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
