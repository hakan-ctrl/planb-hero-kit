"""Blue Friday 12-27 Kasım kurdele rozetini BD kreatiflerine basar (statik + video).
Rozet: ajansın 'Muhteşem Kasım' setinden ayrılan gümüş kurdele (firsat/badge_1227_ribbon.png, 299x71, şeffaf).
Kural (1-11 Kasım rozetiyle aynı): üst marj 1x1 28 / 4x5 34 / 9x16 270, başlık harflerine boşluk 22 / 26 / 28 px.
Yer yoksa başlığın üstündeki zemin şeridi esnetilir, sayfanın geri kalanı aşağı kayar (altta boş zemin kırpılır).
  python badge_1227.py <out_dir> [<out_dir> ...]   -> <out_dir>/badge/ altına aynı adlarla yazar"""
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

K = Path(__file__).parent
ROZET = Image.open(K / "firsat" / "badge_1227_ribbon.png").convert("RGBA")
# format: (rozet yüksekliği, üst marj, başlık harflerine boşluk, başlık kutusu y0, y1)
AYAR = {"1x1": (48, 28, 22, 60, 210), "4x5": (56, 34, 26, 90, 260), "9x16": (52, 270, 28, 280, 420)}
MAX_KAYMA = {"1x1": 40, "4x5": 60, "9x16": 120}


def harf_ustu(img: Image.Image, y0: int, y1: int) -> int:
    """başlık bandında ilk beyaz yazı satırı (orta 80% genişlik)."""
    a = np.asarray(img.convert("RGB")).astype(np.int16)
    W = a.shape[1]
    band = a[y0:y1, int(W * 0.1):int(W * 0.9)]
    satir = (band.min(2) > 200).sum(1) >= 3
    ys = np.nonzero(satir)[0]
    if not len(ys):
        raise SystemExit("başlık bulunamadı")
    return y0 + int(ys[0])


def plan(fmt: str, img: Image.Image):
    h, marj, bosluk, y0, y1 = AYAR[fmt]
    ust = harf_ustu(img, y0, y1)
    D = max(0, marj + h + bosluk - ust)
    if D > MAX_KAYMA[fmt]:
        raise SystemExit(f"{fmt}: kayma {D} px sınırı aşıyor")
    S = ust - 10  # esnetilen şerit: başlığın 10 px üstüne kadar
    w = round(ROZET.width * h / ROZET.height)
    x = round(img.width / 2 - w / 2)
    return {"D": D, "S": S, "h": h, "w": w, "x": x, "y": marj, "ust": ust}


def statik(src: Path, dst: Path, fmt: str, p=None):
    im = Image.open(src).convert("RGB")
    p = p or plan(fmt, im)
    W, H = im.size
    if p["D"]:
        ust = im.crop((0, 0, W, p["S"])).resize((W, p["S"] + p["D"]), Image.LANCZOS)
        alt = im.crop((0, p["S"], W, H - p["D"]))
        yeni = Image.new("RGB", (W, H))
        yeni.paste(ust, (0, 0))
        yeni.paste(alt, (0, p["S"] + p["D"]))
        im = yeni
    r = ROZET.resize((p["w"], p["h"]), Image.LANCZOS)
    im.paste(r, (p["x"], p["y"]), r)
    dst.parent.mkdir(parents=True, exist_ok=True)
    im.save(dst)
    return p


def video(src: Path, dst: Path, p: dict, W: int, H: int):
    rz = dst.parent / f"_rozet_{p['w']}x{p['h']}.png"
    ROZET.resize((p["w"], p["h"]), Image.LANCZOS).save(rz)
    if p["D"]:
        f = (f"[0:v]split[a][b];[a]crop={W}:{p['S']}:0:0,scale={W}:{p['S'] + p['D']}:flags=lanczos[t];"
             f"[b]crop={W}:{H - p['D'] - p['S']}:0:{p['S']}[m];[t][m]vstack[v0];[v0][1:v]overlay={p['x']}:{p['y']},setsar=1[v]")
    else:
        f = f"[0:v][1:v]overlay={p['x']}:{p['y']},setsar=1[v]"
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-i", str(rz), "-filter_complex", f,
           "-map", "[v]", "-map", "0:a?", "-c:v", "libx264", "-crf", "16", "-preset", "slow", "-pix_fmt", "yuv420p",
           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "copy",
           "-movflags", "+faststart", str(dst)]
    subprocess.run(cmd, check=True)


def isle(out: Path):
    hedef = out / "badge"
    for fmt in AYAR:
        st = sorted(p for p in out.glob(f"*_{fmt}.png") if not p.name.startswith("_"))
        if not st:
            continue
        p = statik(st[0], hedef / st[0].name, fmt)
        print(out.name, fmt, p)
        for v in sorted(p for p in out.glob(f"*_{fmt}.mp4") if not p.name.startswith("_")):
            W, H = Image.open(st[0]).size
            video(v, hedef / v.name, p, W, H)


if __name__ == "__main__":
    for d in sys.argv[1:]:
        isle(Path(d))
