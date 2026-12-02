"""BD zemin kütüphanesini başka markanın renk dünyasına taşır (kredisiz; Sahip, 17 Eki 2026: "yeniden üretmek yerine
renk değişikliği daha iyi olmaz mıydı?").
Işık yapısı (LAB L, gren hafif yumuşatılarak) korunur, renk markanın Ekim 26 finallerinden ölçülen rampadan (koyu -> parlak) gelir; ince doku
(yüksek frekanslı L) geri eklenir. Üç markada aynı kıvrım görünmesin diye Zen'de yatay ayna, DD'de ayna + %6 yakınlaştırma.
  python marka_zemin.py --marka zen|dd  ->  brands/<marka>/zemin_calisma/{master,kucuk}/*.png + istemler.json"""
import argparse
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
BD = ROOT / "brands" / "blue-diamond" / "zemin_calisma"
ZEMINLER = ["z1_saten_dalga", "z2_spot", "z3_pencere_isigi", "z4_ipek_kontra", "z5_kostik", "s3_akiskan_dalga",
            "s4_perde_zemin"]
MARKA = {
    "zen": {"klasor": "zen-pirlanta", "rampa": [(0, "#070102"), (0.2, "#200409"), (0.45, "#4a0912"), (0.7, "#861325"),
                                                (0.88, "#b8324a"), (1.0, "#f0b0b8")],
            "gamma": 1.1, "doku": 0.35, "ayna": True, "yakin": 1.0,
            "skala": "#070102 en koyu, #4A0912 bordo, #861325 kırmızı saten, #F0B0B8 en parlak parlama"},
    "dd": {"klasor": "d-diamond", "rampa": [(0, "#ad9550"), (0.3, "#ccb563"), (0.55, "#e2cf80"), (0.78, "#f1e4ad"),
                                            (0.92, "#f9f3d4"), (1.0, "#fffdf4")],
           "gamma": 0.65, "doku": 0.7, "ayna": True, "yakin": 1.06,
           "skala": "#9C8547 en koyu altın, #DCC77A şampanya, #F8F1CF krem, #FFFDF3 en parlak"},
}


def hex2lab(h):
    c = np.array([[[int(h[i:i + 2], 16) for i in (1, 3, 5)]]], np.uint8)
    return cv2.cvtColor(c, cv2.COLOR_RGB2LAB)[0, 0].astype(np.float32)


def rampa(src: np.ndarray, stops, gamma=1.0, doku=0.6, p=(1, 99.7)) -> np.ndarray:
    lab = cv2.cvtColor(src, cv2.COLOR_RGB2LAB).astype(np.float32)
    L = lab[..., 0]
    lo, hi = np.percentile(L, p[0]), np.percentile(L, p[1])
    Ls = cv2.GaussianBlur(L, (0, 0), max(1.0, src.shape[1] / 1800))  # kaynak greni rampada büyümesin
    t = np.clip((Ls - lo) / max(1e-3, hi - lo), 0, 1.0) ** gamma
    xs = np.array([s[0] for s in stops])
    cs = np.array([hex2lab(s[1]) for s in stops])
    out = np.stack([np.interp(t, xs, cs[:, k]) for k in range(3)], -1)
    sig = max(1.5, src.shape[1] / 720)  # 4k'da doku ölçeği kucuk görselle aynı kalsın
    det = L - cv2.GaussianBlur(L, (0, 0), sig)
    out[..., 0] = np.clip(out[..., 0] + det * doku, 0, 255)
    return cv2.cvtColor(np.clip(out, 0, 255).astype(np.uint8), cv2.COLOR_LAB2RGB)


def farklilastir(img: Image.Image, M) -> Image.Image:
    if M["ayna"]:
        img = img.transpose(Image.FLIP_LEFT_RIGHT)
    k = M["yakin"]
    if k > 1.0:
        W, H = img.size
        w, h = round(W / k), round(H / k)
        x0, y0 = (W - w) // 2, (H - h) // 2
        img = img.crop((x0, y0, x0 + w, y0 + h)).resize((W, H), Image.LANCZOS)
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--marka", required=True, choices=list(MARKA))
    a = ap.parse_args()
    M = MARKA[a.marka]
    out = ROOT / "brands" / M["klasor"] / "zemin_calisma"
    (out / "master").mkdir(parents=True, exist_ok=True)
    (out / "kucuk").mkdir(exist_ok=True)
    for z in ZEMINLER:
        src = np.asarray(Image.open(BD / "master" / f"{z}.png").convert("RGB"))
        img = farklilastir(Image.fromarray(rampa(src, M["rampa"], M["gamma"], M["doku"])), M)
        img.save(out / "master" / f"{z}.png", compress_level=3)
        k = img.resize((540, 960), Image.LANCZOS)
        k.convert("RGB").save(out / "kucuk" / f"{z}.jpg", quality=88)
        print(z)
    meta = {"not": "BD zeminlerinden renk aktarımı (kredisiz) — " + M["skala"], "kaynak": "brands/blue-diamond/zemin_calisma/master",
            "rampa": M["rampa"], "gamma": M["gamma"], "doku": M["doku"], "ayna": M["ayna"], "yakinlastirma": M["yakin"],
            "zeminler": ZEMINLER}
    (out / "istemler.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
