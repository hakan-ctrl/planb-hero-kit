"""Yerel (kredisiz) ürün videosu zemini: kayan saten ışığı + yavaş yaklaşma + ışıltı nabzı.
Çıktı: şablonsuz sahne videosu (mp4). Üstüne şablon katmanı + jingle compose_video.py ile eklenir.
  python video_sahne.py <urun_dekupe.png> <format> <cikti.mp4> --zone x,y,w,h --width 0.66 --glints "0.5,0.72,70;0.64,0.16,34"
"""
import argparse
import math
import subprocess
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
from render import CANVAS  # noqa: E402
from sahne import PlakaVideo, ZeminUretici, yerlestir  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cut")
    ap.add_argument("format", choices=list(CANVAS))
    ap.add_argument("out")
    ap.add_argument("--zone", required=True)
    ap.add_argument("--width", type=float, default=0.66)
    ap.add_argument("--glints", default="")
    ap.add_argument("--seconds", type=float, default=10)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--zoom", type=float, default=0.05, help="süre boyunca toplam yaklaşma oranı")
    ap.add_argument("--plate", help="AI zemin plakası (formata önceden kırpılmış). Verilirse prosedürel zemin yerine kullanılır")
    ap.add_argument("--reflection", type=float, default=0.30, help="ürün yansıması (satende 0)")
    ap.add_argument("--plate-zoom", type=float, default=0.03, help="plakanın kendi yaklaşma oranı")
    ap.add_argument("--max-h", type=float, default=0.62, help="ürün yüksekliği / bölge yüksekliği üst sınırı")
    a = ap.parse_args()
    W, H = CANVAS[a.format]
    zone = [int(v) for v in a.zone.split(",")]
    glints = [tuple(float(v) for v in g.split(",")) for g in a.glints.split(";") if g.strip()]
    cut = Image.open(a.cut)
    zu = ZeminUretici(a.format)
    pv = PlakaVideo(Image.open(a.plate), a.format) if a.plate else None
    n = int(a.seconds * a.fps)
    ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(a.fps), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "16",
                           "-pix_fmt", "yuv420p", a.out], stdin=subprocess.PIPE)
    for i in range(n):
        t = i / max(n - 1, 1)
        ease = 0.5 - 0.5 * math.cos(math.pi * t)                  # yumuşak başla/bitir
        kayma = -0.35 + 0.70 * ease                                # ışık soldan sağa kayar
        zemin = pv.kare(kayma, 1.0 + a.plate_zoom * ease) if pv else zu.kare(kayma=kayma)
        # ışıltılar: farklı fazlarda nabız (ana taş ~2.2 sn, mavi pırlanta ~1.6 sn)
        alphas = [max(0.0, math.sin(2 * math.pi * (i / a.fps) / per + ph)) ** 3
                  for per, ph in ((2.2, 0.0), (1.6, 1.3), (2.7, 2.4))][:len(glints)]
        frame, _ = yerlestir(zemin, cut, zone, width_ratio=a.width, max_h_ratio=a.max_h, glints=glints,
                             glint_alphas=alphas, zoom=1.0 + a.zoom * ease, reflection=a.reflection)
        ff.stdin.write(frame.convert("RGB").tobytes())
    ff.stdin.close()
    if ff.wait() != 0:
        sys.exit("ffmpeg hatası")
    print(f"{a.out}: {n} kare, {a.seconds} sn")


if __name__ == "__main__":
    main()
