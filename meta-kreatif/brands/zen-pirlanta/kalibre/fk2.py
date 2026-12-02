"""Cap yüksekliğinden boyut, mürekkep genişliğinden harf aralığı; ağırlık IoU ile seçilir.
  python fk2.py <final.jpg> <satirlar.json> <cikti.json>
satır: {"ad","metin","box":[x0,y0,x1,y1] (yalnız satırın mürekkebi), "cap":[y_üst,y_alt], "agirlik":[...]}"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
FONTS = {"Thin": "ZonaPro-Thin.otf", "Light": "ZonaPro-Light.otf", "Regular": "ZonaPro-Regular-TR.ttf",
         "SemiBold": "ZonaPro-SemiBold.otf", "Bold": "ZonaPro-Bold.otf"}
FDIR = HERE.parent / "fonts"


def line_img(text, f, tr, ws=0):
    W = int(f.getlength(text) + abs(tr) * len(text) + 400)
    H = int(f.size * 2.2)
    L = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(L)
    base = int(f.size * 1.5)
    extra = 0.0
    for i, ch in enumerate(text):  # çift aralığı (kerning) korunur: x_i = len(text[:i+1]) - adv(ch)
        x = 100.0 + f.getlength(text[:i + 1]) - f.getlength(ch) + extra
        d.text((x, base), ch, font=f, fill=255, anchor="ls")
        extra += tr + (ws if ch == " " else 0)
    return np.asarray(L).astype(np.float32) / 255, base


def ink(a, thr=0.45):
    ys, xs = np.nonzero(a > thr)
    return xs.min(), ys.min(), xs.max(), ys.max()


def main():
    im = np.asarray(Image.open(sys.argv[1]).convert("RGB")).astype(np.float32).min(2)
    spec = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
    out = []
    for s in spec:
        x0, y0, x1, y1 = s["box"]
        pad, vp = 12, s.get("dikey_pay", 3)  # dikey pay dar: komşu satırın virgül/aksanı kırpıma girmesin
        crop = im[y0 - vp:y1 + vp + 1, x0 - pad:x1 + pad + 1]
        bg = np.percentile(crop, 30)
        tgt = np.clip((crop - bg) / max(1.0, 240 - bg), 0, 1)
        tb = ink(tgt)
        capH = s["cap"][1] - s["cap"][0] + 1
        best = None
        for wn in s.get("agirlik", list(FONTS)):
            fp = str(FDIR / FONTS[wn])
            ratio = -ImageFont.truetype(fp, 1000).getbbox("H", anchor="ls")[1] / 1000
            for sz in range(round(capH / ratio) - 2, round(capH / ratio) + 3):
                f = ImageFont.truetype(fp, sz, layout_engine=ImageFont.Layout.RAQM)
                a0, _ = line_img(s["metin"], f, 0)  # kerning dahil
                w0 = ink(a0)[2] - ink(a0)[0]
                n = len(s["metin"]) - 1
                tr0 = ((tb[2] - tb[0]) - w0) / n
                for tr in np.arange(tr0 - 0.6, tr0 + 0.61, 0.2):
                    a, base = line_img(s["metin"], f, tr)
                    rb = ink(a)
                    sx0, sy0 = rb[0] - tb[0], rb[1] - tb[1]
                    iou, sx, sy = -1, sx0, sy0
                    for ddy in range(-6, 7):
                        for ddx in range(-6, 7):
                            cx_, cy_ = sx0 + ddx, sy0 + ddy
                            if cx_ < 0 or cy_ < 0:
                                continue
                            rr = a[cy_:cy_ + tgt.shape[0], cx_:cx_ + tgt.shape[1]]
                            if rr.shape != tgt.shape:
                                continue
                            v = np.minimum(rr, tgt).sum() / np.maximum(rr, tgt).sum()
                            if v > iou:
                                iou, sx, sy = v, cx_, cy_
                    if iou < 0:
                        continue
                    if best is None or iou > best["iou"]:
                        best = {"ad": s["ad"], "metin": s["metin"], "agirlik": wn, "boyut": sz,
                                "harf_araligi_px": round(float(tr), 2), "tracking_binde": round(float(tr) * 1000 / sz, 1),
                                "baseline": int(base - sy - vp + y0), "pen_x": round(float(100 - sx - pad + x0), 1),
                                "ink_cx": round(float(x0 + x1) / 2, 1), "iou": round(float(iou), 3)}
        print(json.dumps(best, ensure_ascii=False))
        out.append(best)
    Path(sys.argv[3]).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
