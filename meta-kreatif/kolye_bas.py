"""kolye_kes.py çıktısındaki zincir uzatmasını is_isle statik/videolarına basar (17 Kas 2026).
Kural: zincir kadraj kenarına kadar; kutunun üstünde yukarı doğru silikleşir (tepede %18), yazı satırlarında ek %35;
yazı pikselleri ve rozet üstte kalır; bulanıklık yok.
  python kolye_bas.py <out_klasoru> <ad> --kes <kolye_kes çıktı klasörü> --sablon <sablon.json>"""
import argparse, json, subprocess
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("klasor"); ap.add_argument("ad")
    ap.add_argument("--kes", required=True); ap.add_argument("--sablon", required=True)
    a = ap.parse_args()
    d, k = Path(a.klasor), Path(a.kes)
    sab = json.loads(Path(a.sablon).read_text())
    rozet = Image.open(Path(a.sablon).parent / sab["assets"]["bf_badge"]).convert("RGBA")
    bil = json.loads((k / "uzatma.json").read_text())
    uz = Image.open(k / "uzatma.png")
    kx, ky = bil["kesim_xy"]; kw, kh = bil["kesim_wh"]
    man = json.loads((d / "manifest.json").read_text())
    for c in man["cikti"]:
        if c["tur"] != "statik": continue
        f = c["format"]
        st = Image.open(d / c["dosya"]).convert("RGB"); Wc, Hc = st.size
        x0, y0, w, h = c["urun_kutusu"]
        s = w / kw
        big = uz.resize((max(1, round(uz.width * s)), max(1, round(uz.height * s))), Image.LANCZOS)
        ox, oy = round(x0 - kx * s), round(y0 - ky * s)
        lay = Image.new("RGBA", (Wc, Hc), (0, 0, 0, 0)); lay.paste(big, (ox, oy))
        L = np.asarray(lay).astype(np.float32)
        al = L[..., 3]
        al[y0:y0 + h, x0:x0 + w] = 0
        yy = np.arange(Hc, dtype=np.float32)[:, None]
        al *= np.where(yy < y0, np.clip(0.18 + 0.82 * yy / max(1, y0), 0.18, 1), 1.0)
        S = np.asarray(st).astype(np.float32)
        metin = (S @ np.array([.299, .587, .114])) < 95
        metin[y0:] = False
        satir = ndimage.binary_dilation(metin.any(1), iterations=6)
        al[satir] *= 0.65
        al *= 1 - ndimage.binary_dilation(metin, iterations=1)
        for sl in sab["formats"][f]["slots"]:
            if sl.get("field") == "bf_badge":
                bx, by, bw, bh = sl["box"]
                ra = np.asarray(rozet.resize((bw, bh), Image.LANCZOS))[..., 3] > 12
                ra = ndimage.binary_dilation(ra, iterations=6)
                al[by:by + bh, bx:bx + bw] *= ~ra
        L[..., 3] = al
        Lk = Image.fromarray(np.clip(L, 0, 255).astype(np.uint8), "RGBA")
        Lk.save(d / f"_{a.ad}_zincir_{f}.png")
        o = st.convert("RGBA"); o.alpha_composite(Lk); o.convert("RGB").save(d / c["dosya"])
        v = d / f"{a.ad}_{f}.mp4"
        if v.exists():
            tmp = d / f"_{a.ad}_{f}_tmp.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(v), "-i", str(d / f"_{a.ad}_zincir_{f}.png"),
                            "-filter_complex", "[0:v][1:v]overlay=0:0:format=auto,setsar=1,format=yuv420p[v]", "-map", "[v]", "-map", "0:a?",
                            "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-colorspace", "bt709", "-color_primaries", "bt709",
                            "-color_trc", "bt709", "-c:a", "copy", "-movflags", "+faststart", str(tmp)], check=True)
            tmp.replace(v)
        print(a.ad, f, "tamam", round(s, 3))


if __name__ == "__main__":
    main()
