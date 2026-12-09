#!/usr/bin/env python3
"""Kasım 2026 şablon kilidi (marka bazında). Kilitli markanın görünümü Sahip onayı olmadan değişmez.

Kilit = brands/<marka>/kasim2026/kilit/kilit.json
  - motor_sha: görünümü belirleyen dosyaların sha256'sı (kasim2026*.py, sahne.py, şablon JSON'ları, şablon katmanları,
    zemin, fontlar, kampanya rozetleri). kasim2026.py uret her çalışmada karşılaştırır; fark varsa üretmez.
  - referans: kilit anındaki altın iş (AI master + is.json + sahne argümanları) ve 8 altın statik (A/B × 4 boyut).

  python3 kasim2026_kilit.py dogrula --marka zen            # altın işi yeniden üret, altın statiklerle karşılaştır
  python3 kasim2026_kilit.py dogrula --marka zen --imzala   # çıktılar aynıysa yeni motor_sha'yı kaydet (görünüm değişmedi)
  python3 kasim2026_kilit.py kur --marka zen --master .. --data .. --sahne-arg="--taban 2335"   # ilk kilit (Sahip onayıyla)

Çıktı farklıysa imza atılmaz: görünüm değişmiştir; Sahip'e önce/sonra gösterilip onay alınır, sonra `kur` ile yeniden kilitlenir.
Zen kilidi: 9 Ara 2026, Sahip onayı ("zen için bu son halini kilitle"), altın iş 3001119517 Blue Topaz."""
from __future__ import annotations

import argparse
import hashlib
import json
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).parent
MOTOR = ["kasim2026.py", "kasim2026_sahne.py", "kasim2026_istem.py", "sahne.py"]
FORMATS = ("1x1", "4x5", "9x16_story", "9x16")
TOL_ORT, TOL_P999 = 0.6, 12  # ortalama mutlak fark ve %99,9 dilim (0-255); kütüphane sürümü kaynaklı küçük oynamalar


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def kilit_yolu(marka: str) -> Path:
    import kasim2026 as K
    return ROOT / "brands" / K.MARKA[marka]["dir"] / "kasim2026" / "kilit" / "kilit.json"


def motor_dosyalari(marka: str) -> dict[str, Path]:
    import kasim2026 as K
    M = K.MARKA[marka]
    base = ROOT / "brands" / M["dir"]
    d = {f: ROOT / f for f in MOTOR}
    k26 = base / "kasim2026"
    for p in sorted(k26.rglob("*")):
        if p.is_file() and "kilit" not in p.relative_to(k26).parts and p.suffix.lower() in (
                ".json", ".png", ".jpg", ".jpeg", ".ttf", ".otf"):
            d[f"sablon:{p.relative_to(base)}"] = p
    for v in ("A", "B"):
        z = M["zemin"][v]
        if not z.startswith("#"):
            d[f"zemin:{z}"] = base / z
    kmp = base / "kampanya"
    if kmp.exists():
        for p in sorted(kmp.rglob("*.png")):
            d[f"kampanya:{p.relative_to(base)}"] = p
    if M.get("ses"):
        d[f"ses:{M['ses']}"] = base / M["ses"]
    return d


def motor_sha(marka: str) -> dict[str, str]:
    return {k: sha(p) for k, p in motor_dosyalari(marka).items() if p.exists()}


def kontrol_et(marka: str) -> list[str]:
    """kasim2026.py uret çağırır. Kilit yoksa boş liste; varsa değişen dosyalar."""
    p = kilit_yolu(marka)
    if not p.exists():
        return []
    K = json.loads(p.read_text(encoding="utf-8"))["motor_sha"]
    S = motor_sha(marka)
    return sorted(k for k in set(K) | set(S) if K.get(k) != S.get(k))


def _uret(marka: str, kd: Path, ref: dict, out: Path) -> None:
    for v in ("A", "B"):
        sd = out / f"sahne_{v}"
        subprocess.run([sys.executable, str(ROOT / "kasim2026_sahne.py"), "--marka", marka, "--varyant", v,
                        "--master", str(kd / ref["master"]), "--data", str(kd / ref["data"]), "--cikti", str(sd),
                        *shlex.split(ref.get("sahne_arg", ""))], check=True, capture_output=True)
        subprocess.run([sys.executable, str(ROOT / "kasim2026.py"), "uret", "--marka", marka, "--varyant", v,
                        "--data", str(kd / ref["data"]), "--sahne", str(sd), "--cikti", str(out / v), "--ad", f"REF_{v}",
                        "--kilidi-yoksay"], check=True, capture_output=True)


def dogrula(a) -> None:
    p = kilit_yolu(a.marka)
    if not p.exists():
        sys.exit(f"{a.marka}: kilit yok")
    L = json.loads(p.read_text(encoding="utf-8"))
    kd = p.parent
    fark = kontrol_et(a.marka)
    print("değişen motor dosyaları:", fark or "yok")
    with tempfile.TemporaryDirectory() as t:
        out = Path(t)
        _uret(a.marka, kd, L["referans"], out)
        sonuc, tamam = {}, True
        for v in ("A", "B"):
            for f in FORMATS:
                x = np.asarray(Image.open(out / v / f"REF_{v}_{f}.png").convert("RGB")).astype(np.int16)
                y = np.asarray(Image.open(kd / "altin" / f"{v}_{f}.png").convert("RGB")).astype(np.int16)
                if x.shape != y.shape:
                    sonuc[f"{v}_{f}"] = "boyut farklı"
                    tamam = False
                    continue
                d = np.abs(x - y).max(2)
                o, q = float(d.mean()), float(np.percentile(d, 99.9))
                ok = o <= TOL_ORT and q <= TOL_P999
                tamam &= ok
                sonuc[f"{v}_{f}"] = {"ort": round(o, 3), "p99.9": round(q, 1), "ayni": ok}
                if not ok and a.fark_dizin:
                    Path(a.fark_dizin).mkdir(parents=True, exist_ok=True)
                    shutil.copy(out / v / f"REF_{v}_{f}.png", Path(a.fark_dizin) / f"yeni_{v}_{f}.png")
                    shutil.copy(kd / "altin" / f"{v}_{f}.png", Path(a.fark_dizin) / f"kilitli_{v}_{f}.png")
    print(json.dumps(sonuc, ensure_ascii=False, indent=1))
    if not tamam:
        sys.exit("GÖRÜNÜM DEĞİŞTİ: imza atılmaz. Sahip'e önce/sonra göster (--fark-dizin), onay gelirse `kur` ile yeniden kilitle.")
    print("Görünüm kilitli hal ile aynı.")
    if a.imzala and fark:
        L["motor_sha"] = motor_sha(a.marka)
        p.write_text(json.dumps(L, ensure_ascii=False, indent=1), encoding="utf-8")
        print("imzalandı: yeni motor_sha kaydedildi")


def kur(a) -> None:
    p = kilit_yolu(a.marka)
    kd = p.parent
    (kd / "altin").mkdir(parents=True, exist_ok=True)
    shutil.copy(a.master, kd / "master.png")
    shutil.copy(a.data, kd / "is.json")
    ref = {"master": "master.png", "data": "is.json", "sahne_arg": a.sahne_arg or ""}
    with tempfile.TemporaryDirectory() as t:
        out = Path(t)
        _uret(a.marka, kd, ref, out)
        for v in ("A", "B"):
            for f in FORMATS:
                shutil.copy(out / v / f"REF_{v}_{f}.png", kd / "altin" / f"{v}_{f}.png")
    L = {"marka": a.marka, "aile": "kasim2026", "tarih": a.tarih, "onay": a.onay, "referans": ref,
         "motor_sha": motor_sha(a.marka)}
    p.write_text(json.dumps(L, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"kilit kuruldu: {p.relative_to(ROOT)} ({len(L['motor_sha'])} dosya)")


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    d = sp.add_parser("dogrula")
    d.add_argument("--marka", required=True)
    d.add_argument("--imzala", action="store_true")
    d.add_argument("--fark-dizin")
    k = sp.add_parser("kur")
    k.add_argument("--marka", required=True)
    k.add_argument("--master", required=True)
    k.add_argument("--data", required=True)
    k.add_argument("--sahne-arg", default="")
    k.add_argument("--tarih", required=True)
    k.add_argument("--onay", required=True, help="Sahip onayının kaydı (kim, ne dedi)")
    a = ap.parse_args()
    dogrula(a) if a.cmd == "dogrula" else kur(a)


if __name__ == "__main__":
    main()
