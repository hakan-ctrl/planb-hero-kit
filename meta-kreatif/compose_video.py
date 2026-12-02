#!/usr/bin/env python3
"""Video kompozisyonu: arka plan videosu (Higgsfield) veya durağan görsel + şablonun şeffaf katmanı + marka jingle'ı.

Logo, başlık ve fiyat videoya AI ile değil, şablondan piksel-sabit katman olarak biner.
  python compose_video.py --template brands/blue-diamond/sablon_hero.json --format 4x5 --variant guncel \
      --data brands/blue-diamond/demo_data.json --bg sahne.mp4 --out cikti.mp4
  (--bg bir görselse yavaş yakınlaşma (push-in) uygulanır)
"""
import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from render import CANVAS, TemplateError, render  # noqa: E402

VIDEO_EXT = {".mp4", ".mov", ".webm", ".mkv"}


def probe_duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                         capture_output=True, text=True, check=True)
    return float(out.stdout.strip())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--template", required=True)
    ap.add_argument("--format", required=True, choices=list(CANVAS))
    ap.add_argument("--variant")
    ap.add_argument("--data", required=True)
    ap.add_argument("--bg", required=True, help="arka plan videosu veya görsel")
    ap.add_argument("--out", required=True)
    ap.add_argument("--seconds", type=float, help="süre (varsayılan: şablondaki max_seconds / video süresi)")
    ap.add_argument("--no-audio", action="store_true")
    a = ap.parse_args()

    tpath = Path(a.template)
    T = json.loads(tpath.read_text(encoding="utf-8"))
    data = json.loads(Path(a.data).read_text(encoding="utf-8"))
    V = T.get("video", {})
    W, H = CANVAS[a.format]
    fps = V.get("fps", 30)
    bg = Path(a.bg)
    is_video = bg.suffix.lower() in VIDEO_EXT
    dur = a.seconds or V.get("max_seconds", 10)
    if is_video:
        dur = min(dur, probe_duration(bg))

    try:
        layer, report = render(T, a.format, data, {}, tpath.parent, overlay=True, variant=a.variant)
    except TemplateError as e:
        print(f"HATA: {e}", file=sys.stderr)
        sys.exit(2)
    with tempfile.TemporaryDirectory() as td:
        ov = Path(td) / "overlay.png"
        layer.save(ov)
        if is_video:
            bg_in = ["-i", str(bg)]
            bg_f = f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={fps},setsar=1[bg]"
        else:  # durağan görsel: 10 sn'de %6 yavaş yakınlaşma
            frames = int(dur * fps)
            bg_in = ["-loop", "1", "-i", str(bg)]
            bg_f = (f"[0:v]scale={W * 2}:{H * 2}:force_original_aspect_ratio=increase,crop={W * 2}:{H * 2},"
                    f"zoompan=z='1+0.06*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={W}x{H}:fps={fps},"
                    f"setsar=1[bg]")
        cmd = ["ffmpeg", "-y", "-v", "error", *bg_in, "-i", str(ov)]
        # RGB'de bindir, tek seferde BT.709 YUV'ye çevir ve etiketle: oynatıcılar statikle aynı rengi gösterir
        filt = f"{bg_f};[bg][1:v]overlay=0:0:format=rgb,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[v]"
        maps = ["-map", "[v]"]
        audio = V.get("audio")
        if audio and not a.no_audio:
            ap_ = tpath.parent / audio
            if not ap_.exists():
                print(f"HATA: jingle bulunamadı: {ap_}", file=sys.stderr)
                sys.exit(2)
            fade = V.get("audio_fade_out", 1.0)
            cmd += ["-i", str(ap_)]
            filt += f";[2:a]atrim=0:{dur},afade=t=out:st={max(dur - fade, 0)}:d={fade},asetpts=N/SR/TB[a]"
            maps += ["-map", "[a]", "-c:a", "aac", "-b:a", "192k"]
        # tek GOP (ara anahtar kare yok): koyu degrade zeminde anahtar karede kalite sıçraması (nabız) olmaz
        g = int(dur * fps) + 1
        cmd += ["-filter_complex", filt, *maps, "-t", f"{dur}", "-r", str(fps), "-c:v", "libx264",
                "-preset", "slow", "-crf", "16", "-g", str(g), "-keyint_min", str(g), "-sc_threshold", "0",
                "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                "-color_range", "tv", "-movflags", "+faststart", a.out]
        subprocess.run(cmd, check=True)
    print(json.dumps({"out": a.out, "format": a.format, "seconds": dur, "variant": a.variant,
                      "report": [r for r in report if "uyari" in r or r.get("slot") == "price_block"]},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
