#!/usr/bin/env python3
"""Şablon kilidi: kilitli bir şablonun görünümü onay olmadan değişmesin.

Kilit = şablon JSON'undaki "kilit" bloğu:
  - motor_sha: görünümü belirleyen dosyaların sha256'sı (motor scriptleri, şablonun kendisi, fontlar, logo/rozet/kutu,
    jingle). is_isle.py her çalışmada karşılaştırır; fark varsa üretmez.
  - referans: kilit anındaki altın çıktılar (0,15 ct Tektaş — 3 statik + video ışıltı kareleri) ve onları üreten girdiler.

  python kilit.py dogrula --sablon brands/blue-diamond/sablon_ekim26_yuzuk.json            # altın çıktılarla karşılaştır
  python kilit.py dogrula --sablon ... --imzala   # çıktılar birebir aynıysa yeni motor_sha'yı kaydet (görünüm değişmedi)
  python kilit.py kur --sablon ... --referans-dizin <dir> ...   # ilk kilit (yalnız Sahip onayıyla)

Çıktı farklıysa imza atılmaz: görünüm değişmiştir, Sahip'e önce/sonra gösterilip onay alınır."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).parent
MOTOR = ["render.py", "sahne.py", "is_isle.py", "ai_sahne_hazirla.py", "yerlesim.py", "compose_video.py", "ai_istem.py"]
FORMATS = ("1x1", "4x5", "9x16")
KARE_SN = (0.9, 2.0)  # video ışıltı tepe anları (orta taş, ilk omuz taşı)


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def sablon_sha(T: dict) -> str:
    t = {k: v for k, v in T.items() if k != "kilit"}
    return hashlib.sha256(json.dumps(t, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def motor_dosyalari(T: dict, base: Path) -> dict[str, Path]:
    d = {f: ROOT / f for f in MOTOR}
    for k, rel in T.get("assets", {}).items():
        d[f"asset:{rel}"] = base / rel
    for sec in (T.get("asset_secimi") or {}).get("secenekler", {}).values():  # işe göre seçilen sabit görseller
        for rel in sec.values():
            if rel:  # None = o seçenekte görsel yok (ör. rozetsiz)
                d[f"asset:{rel}"] = base / rel
    for k, f in T.get("fonts", {}).items():
        if isinstance(f, dict) and f.get("file"):
            d[f"font:{f['file']}"] = base / f["file"]
    if T.get("video", {}).get("audio"):
        d[f"audio:{T['video']['audio']}"] = base / T["video"]["audio"]
    return d


def motor_sha(T: dict, base: Path) -> dict[str, str]:
    out = {k: sha(p) for k, p in sorted(motor_dosyalari(T, base).items())}
    out["sablon"] = sablon_sha(T)
    return out


def kontrol(T: dict, base: Path) -> list[str]:
    """Kilitli şablonda değişen dosyalar (boş = kilit sağlam)."""
    K = T.get("kilit")
    if not K:
        return []
    simdi = motor_sha(T, base)
    return sorted(k for k in set(simdi) | set(K["motor_sha"]) if simdi.get(k) != K["motor_sha"].get(k))


def uret(T_path: Path, R: dict, is_dir: Path) -> None:
    base = T_path.parent
    rd = base / R["dizin"]
    master = is_dir / "master.png"
    if not master.exists():
        urllib.request.urlretrieve(R["master_url"], master)
    if sha(master) != R["master_sha"]:
        raise SystemExit("Referans master indirilemedi veya değişmiş (sha farklı)")
    sahne = is_dir / "sahne"
    (is_dir / "is.json").write_text(json.dumps(R["is"], ensure_ascii=False), encoding="utf-8")
    subprocess.run([sys.executable, str(ROOT / "ai_sahne_hazirla.py"), "--master", str(master), "--sablon", str(T_path),
                    "--cikti", str(sahne), "--data", str(is_dir / "is.json"), "--isilti-elle", R["isilti_elle"]],
                   check=True, capture_output=True)
    subprocess.run([sys.executable, str(ROOT / "is_isle.py"), "--sablon", str(T_path), "--data", str(is_dir / "is.json"),
                    "--sahne", str(sahne), "--cikti", str(is_dir / "out"), "--ad", "REF", "--kilidi-yoksay"],
                   check=True, capture_output=True)
    # video: kayıpsız ara kayıttan ışıltı tepe kareleri (son kodlamadan bağımsız, birebir karşılaştırılabilir)
    sys.path.insert(0, str(ROOT))
    from is_isle import Sahne  # noqa: E402
    T = json.loads(T_path.read_text(encoding="utf-8"))
    S = Sahne(T, base, None, [], hazir=sahne, statik_isilti=T["uretim"]["ai"]["hazirla"].get("statik_isilti", 1))
    S.video("4x5", is_dir / "ara_4x5.mp4")
    for t in KARE_SN:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", str(is_dir / "ara_4x5.mp4"), "-frames:v", "1",
                        str(is_dir / f"kare_4x5_{t}.png")], check=True)


def karsilastir(a: Path, b: Path) -> tuple[float, int]:
    x = np.asarray(Image.open(a).convert("RGB")).astype(np.int16)
    y = np.asarray(Image.open(b).convert("RGB")).astype(np.int16)
    if x.shape != y.shape:
        return 999.0, 255
    d = np.abs(x - y)
    return float(d.mean()), int(d.max())


def dogrula(T_path: Path, imzala: bool) -> int:
    T = json.loads(T_path.read_text(encoding="utf-8"))
    base = T_path.parent
    K = T.get("kilit")
    if not K:
        print("Şablon kilitli değil")
        return 1
    R = K["referans"]
    rd = base / R["dizin"]
    is_dir = Path("/tmp/kilit_dogrula")
    if is_dir.exists():
        shutil.rmtree(is_dir)
    is_dir.mkdir(parents=True)
    uret(T_path, R, is_dir)
    ok = True
    for fmt in FORMATS:
        m, mx = karsilastir(rd / f"statik_{fmt}.png", is_dir / "out" / f"REF_{fmt}.png")
        durum = "aynı" if mx <= 2 and m <= 0.02 else "FARKLI"
        ok &= durum == "aynı"
        print(f"statik {fmt}: ort fark {m:.4f}, en büyük {mx} -> {durum}")
    for t in KARE_SN:
        m, mx = karsilastir(rd / f"kare_4x5_{t}.png", is_dir / f"kare_4x5_{t}.png")
        durum = "aynı" if mx <= 2 and m <= 0.02 else "FARKLI"
        ok &= durum == "aynı"
        print(f"video 4x5 {t} sn: ort fark {m:.4f}, en büyük {mx} -> {durum}")
    degisen = kontrol(T, base)
    print("motor değişiklikleri:", ", ".join(degisen) or "yok")
    if ok and imzala and degisen:
        T["kilit"]["motor_sha"] = motor_sha(T, base)
        T["kilit"].setdefault("imzalar", []).append({"degisen": degisen, "not": "çıktılar altın referansla birebir aynı"})
        T_path.write_text(json.dumps(T, ensure_ascii=False, indent=1), encoding="utf-8")
        print("Kilit yeniden imzalandı (görünüm değişmedi).")
    elif not ok:
        print("Görünüm kilitten farklı: imza atılmadı. Önce/sonra Sahip'e gösterilip onay alınmalı.")
    return 0 if ok else 2


def kur(T_path: Path, a) -> None:
    T = json.loads(T_path.read_text(encoding="utf-8"))
    base = T_path.parent
    rd = base / a.dizin
    rd.mkdir(parents=True, exist_ok=True)
    src = Path(a.referans_dizin)
    for fmt in FORMATS:
        shutil.copy(src / f"{a.ad}_{fmt}.png", rd / f"statik_{fmt}.png")
    is_dir = Path("/tmp/kilit_kur")
    if is_dir.exists():
        shutil.rmtree(is_dir)
    is_dir.mkdir(parents=True)
    shutil.copy(a.master, is_dir / "master.png")
    R = {"dizin": a.dizin, "urun": a.urun, "master_url": a.master_url, "master_sha": sha(Path(a.master)),
         "higgsfield_job": a.job, "isilti_elle": a.isilti_elle, "is": json.loads(Path(a.data).read_text(encoding="utf-8"))}
    uret(T_path, R, is_dir)
    for fmt in FORMATS:  # altın statikler, kilit sürecindeki üretimle birebir aynı olmalı (tekrarlanabilirlik)
        m, mx = karsilastir(rd / f"statik_{fmt}.png", is_dir / "out" / f"REF_{fmt}.png")
        if mx > 2:
            raise SystemExit(f"Tekrarlanabilirlik yok: {fmt} fark {mx}")
    for t in KARE_SN:
        shutil.copy(is_dir / f"kare_4x5_{t}.png", rd / f"kare_4x5_{t}.png")
    T["kilit"] = {"tarih": a.tarih, "onay": a.onay, "motor_sha": {}, "referans": R,
                  "kural": "Kilitli şablonun görünümünü değiştiren her değişiklik (motor, istem, renk, yerleşim, video) "
                           "önce/sonra gösterilip Sahip onayıyla yapılır; onaydan sonra kilit yeniden kurulur."}
    T["kilit"]["motor_sha"] = motor_sha(T, base)
    T_path.write_text(json.dumps(T, ensure_ascii=False, indent=1), encoding="utf-8")
    print("Kilit kuruldu:", T_path)


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="komut", required=True)
    d = sp.add_parser("dogrula")
    d.add_argument("--sablon", required=True)
    d.add_argument("--imzala", action="store_true")
    k = sp.add_parser("kur")
    for n in ("--sablon", "--referans-dizin", "--ad", "--master", "--master-url", "--job", "--isilti-elle", "--data",
              "--dizin", "--urun", "--tarih", "--onay"):
        k.add_argument(n, required=True)
    a = ap.parse_args()
    if a.komut == "dogrula":
        sys.exit(dogrula(Path(a.sablon), a.imzala))
    kur(Path(a.sablon), a)


if __name__ == "__main__":
    main()
