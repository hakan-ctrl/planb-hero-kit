#!/usr/bin/env python3
"""Kreatif iş işleyici: şablon + ürün verisi + ürün görseli -> statik (3 format) + video (jingle).

Akış: görsel (packshot veya hazır dekupe) -> [dekupe] -> sahne (şablonun 'uretim' ayarı: plaka | prosedürel)
      -> render.py katmanı -> PNG; video: sahne kareleri (yaklaşma + ışık + ışıltı) + şeffaf katman + jingle.

  python is_isle.py --sablon brands/blue-diamond/sablon_firsat.json --data is.json --gorsel urun.png \
      --cikti out/ --ad BD_9500192734_firsat [--dekupe] [--video]

is.json: şablon alanları (firsat: urun/price/old_price · hero: headline_1/headline_2/options)
         + isteğe bağlı "isilti": [[fx, fy, boyut], ...] (yoksa otomatik), "varyant" (hero: guncel|taksit|fiyatsiz)
Çıktı: <cikti>/<ad>_<fmt>.png|mp4 + manifest.json
"""
from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))
from build_sheets import sheet  # noqa: E402
from render import CANVAS, render  # noqa: E402
from sahne import PlakaVideo, ZeminUretici, _glint, otomatik_isilti, prosedurel_zemin, yerlestir, yerlestir_kutu, yildiz_isilti  # noqa: E402

FORMATS = ("1x1", "4x5", "9x16")


def dekupe_et(src: Path, out: Path) -> Path:
    """Beyaz zeminli packshot -> şeffaf PNG. Bellek sınırı nedeniyle ISNet (BiRefNet bu ortamda sığmıyor)."""
    subprocess.run([sys.executable, str(ROOT / "dekupe.py"), str(src), str(out), "--model", "isnet-general-use"],
                   check=True, capture_output=True)
    return out


def soguk_ton(cut: Image.Image) -> Image.Image:
    a = np.asarray(cut.convert("RGBA")).astype(np.float32)
    a[..., :3] *= np.array([0.95, 0.98, 1.03])
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


def kaydir(img: Image.Image, dy: int, H: int | None = None) -> Image.Image:
    """Tüm kompozisyonu dy kadar yukarı alır (dy<0). Zemin kaydırma payıyla uzatılmışsa (yükseklik > H) yalnız kırpılır;
    değilse alt şerit ayna ile dolar."""
    a = np.asarray(img.convert("RGB"))
    H = H or a.shape[0]
    k = -dy if dy else 0
    if a.shape[0] >= H + k:
        return Image.fromarray(a[k:k + H])
    return Image.fromarray(np.concatenate([a[k:], a[-1:-k - 1:-1]], 0)[:H])


def isilti_takvimi(n: int, seconds: float):
    """Işıltı zaman eğrileri (0–1), yumuşak çan (yükselten kosinüs) — yanıp sönme yok.
    Ana taş (0): 3,3 sn arayla 1,6 sn süren parlama. Omuz taşları: sırayla, 0,9 sn, hafif; ikinci tur 5,2 sn sonra."""
    def can(merkezler, gen, tepe):
        def f(t):
            v = 0.0
            for c in merkezler:
                d = abs(t - c)
                if d < gen / 2:
                    v = max(v, 0.5 * (1 + math.cos(math.pi * d / (gen / 2))))
            return v * tepe
        return f
    out = []
    if n:
        out.append(can([c for c in (0.9, 4.2, 7.5) if c < seconds - 0.8], 1.6, 1.0))
    for j in range(1, n):
        c = 2.0 + (j - 1) * 1.1
        out.append(can([x for x in (c, c + 5.2) if x < seconds - 0.5], 1.0, 0.95))
    return out


class Sahne:
    def __init__(self, T: dict, base: Path, cut: Image.Image | None, glints, hazir: Path | None = None,
                 statik_isilti: int = 1):
        self.T, self.base, self.cut, self.glints = T, base, cut, glints
        self.U = T.get("uretim", {})
        # hazır AI sahnesi (ai_sahne_hazirla.py): ürün + ışık + zemin plakada, son kanvas koordinatında
        self.hazir = json.loads((hazir / "sahne.json").read_text(encoding="utf-8")) if hazir else None
        self.hazir_dir, self.statik_isilti = hazir, statik_isilti

    def dy(self, fmt):
        return 0 if self.hazir else self.U.get("kaydir", {}).get(fmt, 0)

    def isilti(self, fmt):
        """[(fx, fy, boyut)] — boyut: hazır sahnede kanvas px, aksi halde dekupe px (× olcek)."""
        return [tuple(g[:3]) for g in self.hazir["formatlar"][fmt]["isilti"]] if self.hazir else self.glints

    def kare(self, fmt, kayma=None, zoom=1.0, glint_alphas=None):
        """Statik (kayma=None) veya video karesi. Dönüş: RGB(A) görüntü, şablon koordinatında."""
        U = self.U
        if self.hazir:
            F = self.hazir["formatlar"][fmt]
            img = Image.open(self.hazir_dir / F["dosya"]).convert("RGBA")
            info = {"urun_kutusu": F["urun_kutusu"], "olcek": 1.0}
            if kayma is None:
                px, py, pw, ph = F["urun_kutusu"]
                for fx, fy, s in self.isilti(fmt)[:self.statik_isilti]:
                    s = max(6, round(s * 0.55))  # statikte videodaki tepe boyunun yarısı: taşı örtmez
                    g = Image.new("RGBA", (s, s), (255, 255, 255, 0))
                    g.putalpha(Image.fromarray((yildiz_isilti(s) * 0.85 * 255).astype(np.uint8)))
                    img.alpha_composite(g, (round(px + fx * pw - s / 2), round(py + fy * ph - s / 2)))
            return img, info
        if U.get("sahne") == "plaka":
            plate = Image.open(self.base / U["zemin_bos"][fmt]).convert("RGBA")
            img, info = yerlestir_kutu(plate, self.cut, U["urun_alani"][fmt], kacin=U.get("kacin", {}).get(fmt, ()),
                                       glints=self.glints if kayma is None else (), glint_alphas=None,
                                       shadow_strength=U.get("golge", 170))
            return img, info
        zemin = prosedurel_zemin(fmt) if kayma is None else ZeminUretici(fmt).kare(kayma=kayma)
        zone = self.T["scene"]["product_zone"][fmt]
        return yerlestir(zemin, self.cut, zone, width_ratio=U.get("genislik", {}).get(fmt, 0.62), glints=self.glints,
                         glint_alphas=glint_alphas, zoom=zoom, reflection=U.get("yansima", 0.30))

    def statik(self, fmt):
        img, info = self.kare(fmt)
        return kaydir(img, self.dy(fmt), CANVAS[fmt][1]).convert("RGB"), info

    def video_sabit(self, fmt, out: Path, seconds=10, fps=30):
        """Sabit kamera: kare = statik plakanın birebir pikselleri + yalnız taş noktalarında ışıltı.
        Yaklaşma ve ışık süpürmesi yok; zemin piksel piksel sabit kaldığı için titreme/kaynama olmaz.
        Ara kayıt kayıpsız (qp 0): tek kayıplı kodlama compose_video'da yapılır."""
        W, H = CANVAS[fmt]
        dy = self.dy(fmt)
        static, info = self.kare(fmt, kayma=0)
        base = np.asarray(kaydir(static, dy, H).convert("RGB")).astype(np.float32)
        px, py, pw, ph = info["urun_kutusu"]
        py += dy
        k = info["olcek"]
        ham = self.hazir["formatlar"][fmt]["isilti"] if self.hazir else [list(g) + [g[2] * 0.4] for g in self.glints]
        noktalar = []
        yy, xx = np.mgrid[0:H, 0:W]
        for fx, fy, size, cap in (list(g) + [g[2] * 0.4] if len(g) == 3 else g for g in ham):
            s = max(6, round(size * k))
            cx, cy = px + fx * pw, py + fy * ph
            # taşın kendisi de parlar: taş çapında yumuşak disk (parlak taş üstünde yıldız tek başına seçilmiyor)
            r = max(2.0, cap * k / 2)
            x0, y0, x1, y1 = (max(0, int(cx - 2 * r)), max(0, int(cy - 2 * r)), min(W, int(cx + 2 * r) + 1), min(H, int(cy + 2 * r) + 1))
            disk = np.exp(-(((xx[y0:y1, x0:x1] - cx) ** 2 + (yy[y0:y1, x0:x1] - cy) ** 2) / (2 * (r / 1.6) ** 2)))
            noktalar.append((round(cx - s / 2), round(cy - s / 2), yildiz_isilti(s), (x0, y0, disk.astype(np.float32))))
        takvim = isilti_takvimi(len(noktalar), seconds)
        ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                               "-r", str(fps), "-i", "-", "-c:v", "libx264rgb", "-qp", "0", "-preset", "ultrafast",
                               "-pix_fmt", "rgb24", str(out)], stdin=subprocess.PIPE)  # kayıpsız RGB: renk dönüşümü yok
        for i in range(int(seconds * fps)):
            t = i / fps
            fr = base.copy()
            for (x0, y0, al, (dx0, dy0, disk)), guc in zip(noktalar, (f(t) for f in takvim)):
                if guc < 0.004:
                    continue
                dh, dw = disk.shape
                reg = fr[dy0:dy0 + dh, dx0:dx0 + dw]
                reg += (255 - reg) * (0.45 * guc * disk)[..., None]
                h, w = al.shape
                xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
                a = al[ya - y0:yb - y0, xa - x0:xb - x0, None] * guc
                fr[ya:yb, xa:xb] = fr[ya:yb, xa:xb] * (1 - a) + 255 * a
            ff.stdin.write(np.clip(fr, 0, 255).astype(np.uint8).tobytes())
        ff.stdin.close()
        if ff.wait() != 0:
            raise RuntimeError("ffmpeg sahne hatası")

    def video(self, fmt, out: Path, seconds=10, fps=30, zoom=0.035):
        if self.U.get("video_hareket") == "sabit":
            return self.video_sabit(fmt, out, seconds, fps)
        W, H = CANVAS[fmt]
        dy = self.dy(fmt)
        glints = self.isilti(fmt)
        ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                               "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "16",
                               "-pix_fmt", "yuv420p", str(out)], stdin=subprocess.PIPE)
        n = int(seconds * fps)
        plaka = self.hazir is not None or self.U.get("sahne") == "plaka"
        if plaka:  # kaydırma sahne karesinden önce: video kareleri doğrudan hedef boyutta
            static, info = self.kare(fmt, kayma=0)
            static = kaydir(static, dy, H).convert("RGBA")
            kaynak = None
            if self.hazir and self.hazir["formatlar"][fmt].get("dosya_2x"):  # master'dan 2x plaka: daha temiz detay
                kaynak = Image.open(self.hazir_dir / self.hazir["formatlar"][fmt]["dosya_2x"]).convert("RGB")
            pv = PlakaVideo(static, fmt, isik_gucu=0.45, kaynak=kaynak)
            px, py, pw, ph = info["urun_kutusu"]
            py += dy
            k = info["olcek"]
            noktalar = [(px + fx * pw, py + fy * ph, size * k) for fx, fy, size in glints]
        for i in range(n):
            t = i / max(n - 1, 1)
            ease = 0.5 - 0.5 * math.cos(math.pi * t)
            kayma = -0.35 + 0.70 * ease
            if plaka:
                # ışıltı: yavaş, yumuşak nefes (yanıp sönme yok); ana taş belirgin, diğerleri hafif
                sec = i / fps
                guc = [(0.55 + 0.45 * math.sin(2 * math.pi * sec / 3.4)) * 0.85,
                       0.35 * max(0.0, math.sin(2 * math.pi * sec / 4.6 + 1.3)) ** 2,
                       0.35 * max(0.0, math.sin(2 * math.pi * sec / 5.2 + 2.6)) ** 2][:len(noktalar)]
                fr = pv.kare(kayma, 1.0 + zoom * ease, [(x, y, s, g) for (x, y, s), g in zip(noktalar, guc)])
            else:
                alphas = [max(0.0, math.sin(2 * math.pi * (i / fps) / per + phs)) ** 3
                          for per, phs in ((2.2, 0.0), (1.6, 1.3), (2.7, 2.4))][:len(glints)]
                fr, _ = self.kare(fmt, kayma=kayma, zoom=1.0 + 0.05 * ease, glint_alphas=alphas)
            ff.stdin.write((fr if plaka else kaydir(fr, dy, H)).convert("RGB").tobytes())
        ff.stdin.close()
        if ff.wait() != 0:
            raise RuntimeError("ffmpeg sahne hatası")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sablon", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--gorsel", help="ürün görseli: beyaz zeminli packshot (--dekupe) veya şeffaf PNG")
    ap.add_argument("--sahne", help="ai_sahne_hazirla.py çıktı klasörü: ürün + ışık + zemin hazır plakalar "
                                    "(şablonun metin katmanı üstüne biner; --gorsel gerekmez)")
    ap.add_argument("--statik-isilti", type=int, default=1, help="hazır sahnede statiğe eklenecek ışıltı sayısı")
    ap.add_argument("--kilidi-yoksay", action="store_true", help="kilit doğrulaması için (kilit.py); üretimde kullanılmaz")
    ap.add_argument("--cikti", required=True)
    ap.add_argument("--ad", required=True, help="dosya adı öneki, ör. BD_9500192734_firsat")
    ap.add_argument("--dekupe", action="store_true")
    ap.add_argument("--video", action="store_true")
    a = ap.parse_args()
    tpath = Path(a.sablon)
    T = json.loads(tpath.read_text(encoding="utf-8"))
    base = tpath.parent
    data = json.loads(Path(a.data).read_text(encoding="utf-8"))
    out = Path(a.cikti)
    if "golge" in data:  # işe özel temas gölgesi (kolyede 0: zincir/uç altında leke olmasın)
        T.setdefault("uretim", {})["golge"] = data["golge"]
    out.mkdir(parents=True, exist_ok=True)
    if T.get("kilit") and not a.kilidi_yoksay:  # kilitli şablon: görünümü belirleyen dosyalar kilitteki gibi mi
        from kilit import kontrol
        degisen = kontrol(T, base)
        if degisen:
            ap.error(f"Kilitli şablon ({T['kilit']['tarih']}, {T['kilit']['onay']}): kilitten sonra değişen dosyalar: "
                     f"{', '.join(degisen)}. Görünüm değişmiş olabilir — önce: python kilit.py dogrula --sablon {a.sablon}")
    if T.get("uretim", {}).get("sahne") == "ai" and not a.sahne:
        ap.error("Bu şablon AI sahnesi ister: önce ai_istem.py + Higgsfield + ai_sahne_hazirla.py, sonra --sahne <klasör>")
    if a.sahne:
        n_isilti = T.get("uretim", {}).get("ai", {}).get("hazirla", {}).get("statik_isilti", a.statik_isilti)
        S = Sahne(T, base, None, [], hazir=Path(a.sahne), statik_isilti=n_isilti)
        glints = {f: S.isilti(f) for f in FORMATS}
    else:
        if not a.gorsel:
            ap.error("--gorsel veya --sahne gerekli")
        gorsel = Path(a.gorsel)
        if a.dekupe:
            gorsel = dekupe_et(gorsel, out / f"_{a.ad}_dekupe.png")
        cut = soguk_ton(Image.open(gorsel))
        glints = [tuple(g) for g in data.get("isilti") or otomatik_isilti(cut)]
        S = Sahne(T, base, cut, glints)
    variant = data.get("varyant")
    manifest = {"sablon": T["name"], "ad": a.ad, "isilti": glints, "cikti": []}
    if a.sahne:
        manifest["sahne"] = str(Path(a.sahne).resolve())
    imgs = []
    for fmt in FORMATS:
        bg, info = S.statik(fmt)
        img, rep = render(T, fmt, data, {"background": bg}, base, variant=variant)
        p = out / f"{a.ad}_{fmt}.png"
        img.convert("RGB").save(p)
        imgs.append(img)
        manifest["cikti"].append({"format": fmt, "tur": "statik", "dosya": p.name, "urun_kutusu": info["urun_kutusu"],
                                  "uyari": [r["uyari"] for r in rep if "uyari" in r]})
    sheet(imgs, ["1:1", "4:5", "9:16"], 0.4, 3, out / f"{a.ad}_pano.png")
    if a.video:
        (out / "_data.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        for fmt in T.get("uretim", {}).get("video", ["4x5", "9x16"]):
            sv = out / f"_{a.ad}_sahne_{fmt}.mp4"
            S.video(fmt, sv)
            p = out / f"{a.ad}_{fmt}.mp4"
            cmd = [sys.executable, str(ROOT / "compose_video.py"), "--template", str(tpath), "--format", fmt,
                   "--data", str(out / "_data.json"), "--bg", str(sv), "--out", str(p)]
            if variant:
                cmd += ["--variant", variant]
            subprocess.run(cmd, check=True, capture_output=True)
            manifest["cikti"].append({"format": fmt, "tur": "video", "dosya": p.name})
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False))


if __name__ == "__main__":
    main()
