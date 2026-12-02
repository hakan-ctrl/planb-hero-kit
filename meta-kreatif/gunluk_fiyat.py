#!/usr/bin/env python3
"""Diamond Generator günlük fiyat kontrolü (Sahip, 18 Eki 2026: "orayı hep güncel tut. 24 saatte bir fiyatları kontrol et").

Girdi:
  --isler   isler koleksiyonunun dışa aktarımı (ArtifactData list out_dir -> klasör; *.json)
  --site    tarayıcıdan okunan güncel sayfa verisi: {"<kod>": {"fiyat": 20990, "eski": 22990, "rozet": "son10"|"son90"|null}}
  --cikti   çalışma klasörü
Ne yapar:
  surum 2, durum hazir, ek.uretim dolu Blue Diamond işlerini alır; fiyat/eski fiyat/rozet sitedekiyle aynıysa dokunmaz.
  Değişenlerde: master'ı indirir (kredisiz), ai_sahne_hazirla.py + is_isle.py --video + paketle.py çalıştırır.
  Rozet yoksa veya tanınmıyorsa üretmez, 'sorun' olarak bildirir.
Çıktı (stdout JSON): {"degismeyen": [...], "guncellenen": [{doc_id, kod, eski_deger, yeni_deger, klasor, dosyalar}], "sorun": [...]}
Yükleme ve db yazımı çağıran oturumun işidir (asset yükle -> ciktilar, urun.fiyat/eski_fiyat, ek.kirmizi_kutu, mesaj, guncelleme)."""
import argparse
import glob
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent
ROZET = {"son10", "son90"}


def run(cmd):
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f"{cmd[1]} hata: {r.stderr[-800:]}")
    return r.stdout


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--isler", required=True)
    ap.add_argument("--site", required=True)
    ap.add_argument("--cikti", required=True)
    a = ap.parse_args()
    site = json.loads(Path(a.site).read_text(encoding="utf-8"))
    out = Path(a.cikti)
    out.mkdir(parents=True, exist_ok=True)
    rapor = {"degismeyen": [], "guncellenen": [], "sorun": []}
    for f in sorted(glob.glob(str(Path(a.isler) / "*.json"))):
        doc = json.loads(Path(f).read_text(encoding="utf-8"))
        d = doc.get("data", doc)
        doc_id = doc.get("id") or Path(f).stem
        ur = (d.get("ek") or {}).get("uretim")
        if d.get("surum") != 2 or d.get("durum") != "hazir" or d.get("ornek") or not ur or d.get("marka") != "Blue Diamond":
            continue
        kod = d["urun"]["kod"]
        s = site.get(kod)
        if not s:
            rapor["sorun"].append({"doc_id": doc_id, "kod": kod, "neden": "sayfa okunamadı"})
            continue
        eski_deger = {"fiyat": d["urun"].get("fiyat"), "eski": d["urun"].get("eski_fiyat"), "rozet": d["ek"].get("kirmizi_kutu")}
        yeni = {"fiyat": s.get("fiyat"), "eski": s.get("eski"), "rozet": s.get("rozet")}
        if yeni == eski_deger:
            rapor["degismeyen"].append(kod)
            continue
        if yeni["rozet"] not in ROZET or not yeni["fiyat"]:
            rapor["sorun"].append({"doc_id": doc_id, "kod": kod, "neden": f"rozet/fiyat okunamadı: {yeni}", "eski_deger": eski_deger})
            continue
        try:
            K = out / kod
            (K / "sahne").mkdir(parents=True, exist_ok=True)
            master = K / "master.png"
            if not master.exists():
                r = subprocess.run(["curl", "-sS", "--fail", "-o", str(master), ur["master_url"]], capture_output=True)
                if r.returncode:
                    raise RuntimeError("master indirilemedi")
            data = {"urun": ur["kreatif_adi"], "price": yeni["fiyat"], "kirmizi_kutu": yeni["rozet"]}
            if yeni["eski"] and yeni["eski"] > yeni["fiyat"]:
                data["old_price"] = yeni["eski"]
            if ur.get("renkli_tas"):
                data["renkli_tas"] = ur["renkli_tas"]
            (K / "is.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            sab = ur["sablon_dosyasi"]
            run([sys.executable, "ai_sahne_hazirla.py", "--master", str(master), "--sablon", sab, "--data", str(K / "is.json"),
                 "--cikti", str(K / "sahne"), "--isilti-elle", ur["isilti_elle"]])
            run([sys.executable, "is_isle.py", "--sablon", sab, "--data", str(K / "is.json"), "--sahne", str(K / "sahne"),
                 "--video", "--cikti", str(K / "out"), "--ad", f"BD_{kod}_yuzuk"])
            pk = json.loads(run([sys.executable, "paketle.py", "--cikti", str(K / "out"), "--ad", f"BD_{kod}_yuzuk",
                                 "--onek", "BD", "--kod", kod]))
            rapor["guncellenen"].append({"doc_id": doc_id, "kod": kod, "eski_deger": eski_deger, "yeni_deger": yeni,
                                         "klasor": str(K / "out"), "zip": pk["zip"], "eksik": pk["eksik"],
                                         "dosyalar": [{"format": x["format"], "tur": x["tur"], "yol": x["kaynak"], "dosya": x["ad"]} for x in pk["dosyalar"]]})
        except Exception as e:  # tek ürünün hatası diğerlerini durdurmaz
            rapor["sorun"].append({"doc_id": doc_id, "kod": kod, "neden": str(e)[:500], "eski_deger": eski_deger, "yeni_deger": yeni})
    print(json.dumps(rapor, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
