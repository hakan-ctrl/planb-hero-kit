#!/usr/bin/env python3
"""Deterministik Meta reklam layout motoru.

Template JSON (marka + layout) + veri JSON (+ arka plan / ürün / logo görselleri) -> PNG.
Tüm konumlar hedef canvas üzerinde mutlak piksel. Bu katmanda AI yok:
logo, ürün adı, fiyat, badge her render'da aynı koordinat ve boyutta çıkar.

Kullanım:
  python render.py --template templates/secenek_A.json --format 4x5 --data demo/data.json \
      --asset product=demo/product.png --asset logo_dark=demo/logo_dark.png --out out.png [--debug] [--overlay]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from fontTools.ttLib import TTFont
from PIL import Image, ImageColor, ImageDraw, ImageFont

# Meta 9:16 birleşik safe zone (Stories + Reels, Mart 2026): üst %14, alt %35, yanlar %6.
SAFE_ZONES = {
    "9x16": {"left": 65, "top": 270, "right": 65, "bottom": 672},
}
CANVAS = {"4x5": (1080, 1350), "1x1": (1080, 1080), "9x16": (1080, 1920)}
CRITICAL_TYPES = {"text", "text_runs", "price", "price_block", "price_row", "badge", "logo"}


class TemplateError(Exception):
    pass


# ---------------------------------------------------------------- yardımcılar
def color(value, palette: dict):
    """'primary' -> palet; '#RRGGBB' veya '#RRGGBBAA' -> RGBA tuple."""
    if isinstance(value, (list, tuple)):
        return tuple(value) if len(value) == 4 else (*value, 255)
    v = palette.get(value, value)
    if not isinstance(v, str) or not v.startswith("#"):
        raise TemplateError(f"Renk çözülemedi: {value!r}")
    if len(v) == 9:
        r, g, b = ImageColor.getrgb(v[:7])
        return (r, g, b, int(v[7:9], 16))
    return (*ImageColor.getrgb(v), 255)


def gradient(size, stops, palette, direction="vertical"):
    w, h = size
    img = Image.new("RGBA", size)
    n = h if direction == "vertical" else w
    cols = [(float(p), color(c, palette)) for p, c in stops]
    line = Image.new("RGBA", (1, n) if direction == "vertical" else (n, 1))
    px = line.load()
    for i in range(n):
        t = i / max(n - 1, 1)
        for (p0, c0), (p1, c1) in zip(cols, cols[1:]):
            if p0 <= t <= p1:
                k = 0 if p1 == p0 else (t - p0) / (p1 - p0)
                c = tuple(round(a + (b - a) * k) for a, b in zip(c0, c1))
                break
        else:
            c = cols[0][1] if t < cols[0][0] else cols[-1][1]
        px[(0, i) if direction == "vertical" else (i, 0)] = c
    return line.resize(size, Image.NEAREST)


def fill_image(size, spec, palette):
    if isinstance(spec, dict) and spec.get("gradient"):
        return gradient(size, spec["gradient"], palette, spec.get("direction", "vertical"))
    return Image.new("RGBA", size, color(spec, palette))


class Fonts:
    def __init__(self, spec: dict, base: Path):
        self.spec, self.base, self._cache, self._cmaps = spec, base, {}, {}

    def path(self, key):
        if key not in self.spec:
            raise TemplateError(f"Font tanımı yok: {key}")
        p = Path(self.spec[key]["file"])
        return p if p.is_absolute() else (self.base / p)

    def get(self, key, size):
        """Değişken fontlarda eksenler isimle ayarlanır: {"wght": 400, "opsz": 72}; verilmeyen eksen varsayılanda kalır."""
        ck = (key, size)
        if ck not in self._cache:
            p = self.path(key)
            if not p.exists():
                raise TemplateError(f"Font dosyası bulunamadı: {p}")
            f = ImageFont.truetype(str(p), size, layout_engine=ImageFont.Layout.RAQM)
            want = dict(self.spec[key].get("axes", {}))
            if self.spec[key].get("wght") is not None:
                want.setdefault("wght", self.spec[key]["wght"])
            if want:
                tt = TTFont(str(p))
                if "fvar" not in tt:
                    raise TemplateError(f"{key}: sabit font, eksen ayarlanamaz ({', '.join(want)})")
                vals = []
                for a in tt["fvar"].axes:
                    v = want.pop(a.axisTag, a.defaultValue)
                    vals.append(min(max(v, a.minValue), a.maxValue))
                if want:
                    raise TemplateError(f"{key}: fontta olmayan eksen: {', '.join(want)}")
                f.set_variation_by_axes(vals)
            # "kern": true -> harf aralıklı çizimde fontun çift aralıkları (AV, TA...) korunur (Zen/DD kalibrasyonu)
            f.kern_on = bool(self.spec[key].get("kern"))
            self._cache[ck] = f
        return self._cache[ck]

    def tracking(self, key, size, override=None):
        """Harf aralığı px: slot değeri > font tanımındaki varsayılan; birim = em'in binde biri."""
        v = override if override is not None else self.spec[key].get("tracking", 0)
        return v * size / 1000

    def stroke(self, key, size):
        """Sahte kalınlaştırma (kontur) px: font tanımındaki "stroke" em'in binde biri. Gerçek font gelince 0."""
        return self.spec[key].get("stroke", 0) * size / 1000

    def word_space(self, key, size):
        """Kelime boşluğuna eklenen px (em'in binde biri): sıkı harf aralığında kelimeler birbirine yapışmasın."""
        return self.spec[key].get("word_space", 0) * size / 1000

    def check_glyphs(self, key, text):
        p = str(self.path(key))
        if p not in self._cmaps:
            self._cmaps[p] = TTFont(p).getBestCmap()
        missing = sorted({ch for ch in text if not ch.isspace() and ord(ch) not in self._cmaps[p]})
        if missing:
            raise TemplateError(f"'{key}' fontunda eksik glif: {' '.join(missing)} — font değişmeli")


def text_width(font, s, tracking_px):
    return font.getlength(s) + tracking_px * max(len(s) - 1, 0)


def kern_x(font, s, i):
    """Kerning'li yerleşimde i. karakterin kalem konumu (harf aralığı hariç): len(s[:i+1]) - adv(s[i])."""
    return font.getlength(s[:i + 1]) - font.getlength(s[i])


def draw_text_line(draw, xy, s, font, fill, tracking_px, stroke=0, word_space=0):
    x, y = xy
    kw = {"stroke_width": stroke, "stroke_fill": fill} if stroke else {}
    if not tracking_px and not word_space:
        draw.text((x, y), s, font=font, fill=fill, anchor="ls", **kw)
        return
    if getattr(font, "kern_on", False):
        extra = 0.0
        for i, ch in enumerate(s):
            draw.text((x + kern_x(font, s, i) + extra, y), ch, font=font, fill=fill, anchor="ls", **kw)
            extra += tracking_px + (word_space if ch == " " else 0)
        return
    for ch in s:
        draw.text((x, y), ch, font=font, fill=fill, anchor="ls", **kw)
        x += font.getlength(ch) + tracking_px + (word_space if ch == " " else 0)


def wrap(font, text, width, max_lines, tracking_px):
    words, lines, cur = text.split(), [], ""
    for w in words:
        cand = f"{cur} {w}".strip()
        if text_width(font, cand, tracking_px) <= width:
            cur = cand
        else:
            if not cur:  # tek kelime sığmıyor
                return None
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines if len(lines) <= max_lines else None


def fmt_price(amount, pf: dict) -> str:
    dec = pf.get("decimals", 0)
    s = f"{amount:,.{dec}f}"  # 45,900.00
    s = s.replace(",", "\0").replace(".", pf.get("decimal_sep", ",")).replace("\0", pf.get("thousands", "."))
    return pf.get("pattern", "{amount} ₺").format(amount=s)


def align_x(box, w, align):
    x, _, bw, _ = box
    return {"left": x, "center": x + (bw - w) / 2, "right": x + bw - w}[align]


# ---------------------------------------------------------------- slot çizicileri
def tr_upper(s: str) -> str:
    """Türkçe büyük harf: i -> İ, ı -> I (str.upper() 'i'yi 'I' yapar)."""
    return s.replace("i", "İ").replace("ı", "I").upper()


def render_text_baseline(canvas, slot, data, T, fonts, report):
    """Baseline'a sabit tek satır: satır, içerdiği harflerden bağımsız olarak aynı çizgiye oturur.
    box = izin verilen alan (genişlik = maksimum satır genişliği), baseline = mutlak y.
    buyuk_harf: metin Türkçe kurala göre büyük harfe çevrilir. ink_center: mürekkep (görünen harf) ortalanır."""
    text = str(data.get(slot["field"], "")).strip()
    if slot.get("buyuk_harf"):
        text = tr_upper(" ".join(text.split()))
    if not text:
        if slot.get("required"):
            raise TemplateError(f"Zorunlu metin boş: {slot['field']}")
        return
    fonts.check_glyphs(slot["font"], text)
    x, y, w, h = slot["box"]
    size, min_size = slot["size"], slot.get("min_size", slot["size"])
    while size >= min_size:
        font = fonts.get(slot["font"], size)
        tr = fonts.tracking(slot["font"], size, slot.get("tracking"))
        tw = text_width(font, text, tr)
        if tw <= w:
            break
        size -= 1
    else:
        raise TemplateError(f"'{slot['field']}' genişliğe sığmıyor (max {w}px, min {min_size}px): {text!r}")
    align = slot.get("align", "center")
    cx = slot.get("center_x", x + w / 2)
    lx = {"left": x, "center": cx - tw / 2, "right": x + w - tw}[align]
    st = fonts.stroke(slot["font"], size) if slot.get("stroke") else 0  # sahte kalınlaştırma: yalnız slot isterse
    if align == "center" and slot.get("ink_center"):
        (ix0, _, ix1, _), _ = line_ink(font, text, tr, st)
        lx = cx - (ix0 + ix1) / 2
    draw_text_line(ImageDraw.Draw(canvas), (lx, slot["baseline"]), text, font, color(slot["color"], T["colors"]), tr, st)
    ink = font.getbbox(text, anchor="ls")
    report.append({"slot": slot["field"], "font_px": size, "shrunk": size < slot["size"],
                   "ink": [round(lx + ink[0]), round(slot["baseline"] + ink[1]), round(tw), round(ink[3] - ink[1])]})


def render_price_block(canvas, slot, data, T, fonts, report):
    """1 veya 2 kolonlu ct./fiyat bloğu. Her kolon: etiket (üst) + fiyat (alt) [+ taksit satırı].
    2 kolonda aralarına ince dikey ayraç çizilir. mode: current | installment."""
    opts = data.get("options")
    if not opts:
        if data.get("price_new") is None:
            raise TemplateError("Fiyat verisi yok (options veya price_new) — fiyatlı varyant için zorunlu")
        opts = [{"label": data.get("price_label", ""), "price": data["price_new"],
                 "installment_amount": data.get("installment_amount")}]
    if len(opts) > 2:
        raise TemplateError(f"Fiyat bloğu en fazla 2 seçenek alır, {len(opts)} geldi")
    pf = T.get("price_format", {})
    mode = slot.get("mode", "current")
    L, P, S = slot["label"], slot["price"], slot.get("suffix", {})
    if L.get("scale", 1.0) != 1.0:  # karat etiketi büyütme: kalibre boyutu korunur, çarpan render'da uygulanır
        L = {**L, "size": round(L["size"] * L["scale"])}
    k = slot.get("scale", 1.0)  # blok ölçeği: etiket + eski fiyat + güncel fiyat + taksit satırı birlikte
    if k != 1.0:
        cx0_, off_ = slot.get("center_x", 540), slot.get("col_offset", 165)
        lim = (slot["box"][2] / 2) if len(opts) == 1 else off_ - slot.get("min_gap_to_divider", 24)
        while k > 1.0:  # en geniş fiyat metni kolona sığana kadar ölçeği kıs
            ps = round(P["size"] * k)
            f_ = fonts.get(P["font"], ps)
            tr_ = fonts.tracking(P["font"], ps, P.get("tracking"))
            widest = 0
            for o in opts:
                amt = o["price"]
                if mode == "installment":
                    n_ = slot["installment"].get("count", 3)
                    amt = o.get("installment_amount") or -(-amt // n_)
                widest = max(widest, text_width(f_, fmt_price(amt, pf), tr_))
            if widest / 2 <= lim:
                break
            k = round(k - 0.01, 2)
        k = max(k, 1.0)
        L = {**L, "size": round(L["size"] * k)}
        P = {**P, "size": round(P["size"] * k)}
        if S:
            S = {**S, "size": round(S.get("size", L["size"]) * k)}
            if "baseline_offset" in S:
                S["baseline_offset"] = round(S["baseline_offset"] * k)
        report.append({"slot": "fiyat_olcek", "istenen": slot.get("scale"), "uygulanan": k})
    lf, pf_font = fonts.get(L["font"], L["size"]), fonts.get(P["font"], P["size"])
    cx0, off = slot.get("center_x", 540), slot.get("col_offset", 165)
    centers = [cx0] if len(opts) == 1 else [cx0 - off, cx0 + off]
    half_limit = (slot["box"][2] / 2) if len(opts) == 1 else off - slot.get("min_gap_to_divider", 24)
    draw = ImageDraw.Draw(canvas)
    lc, pc = color(L["color"], T["colors"]), color(P["color"], T["colors"])
    L0 = L
    ink_top, last_base, texts = 10 ** 9, P["baseline"], []
    for c, o in zip(centers, opts):
        price = o["price"]
        if mode == "installment":
            ins = slot["installment"]
            n = ins.get("count", 3)
            amt = o.get("installment_amount") or (-(-price // n) if ins.get("rounding", "ceil") == "ceil" else round(price / n))
            ptxt = fmt_price(amt, pf)
            stxt = S.get("text", "x {count} Taksit").format(count=n)
        elif mode == "current":
            ptxt, stxt = fmt_price(price, pf), None
        else:
            raise TemplateError(f"Bilinmeyen fiyat modu: {mode}")
        old = o.get("old_price")
        O = slot.get("old")
        if mode == "current" and O and old and old > price and slot.get("show_old", True):
            # eski fiyat: üstü çizili, küçük. place="ustte" (varsayılan): güncel fiyatın hemen üstünde, etiket bir satır yukarı.
            # place="inline": güncel fiyatın solunda aynı baseline (sığmazsa üstte). Güncel fiyat her durumda sabit konumda.
            osz = round(P["size"] * O.get("scale", 0.58))
            of = fonts.get(O.get("font", P["font"]), osz)
            otxt = fmt_price(old, pf)
            fonts.check_glyphs(O.get("font", P["font"]), otxt)
            otr = fonts.tracking(O.get("font", P["font"]), osz, O.get("tracking"))
            ptr = fonts.tracking(P["font"], P["size"], P.get("tracking"))
            ow, nw, gap = text_width(of, otxt, otr), text_width(pf_font, ptxt, ptr), O.get("gap", 22)
            ocol = color(O.get("color", P["color"]), T["colors"])
            if O.get("place", "ustte") == "inline" and nw / 2 + gap + ow <= half_limit:
                ox, obase, nx = c - nw / 2 - gap - ow, P["baseline"], c - nw / 2
                place = "inline"
            else:
                pcap = pf_font.getbbox("0", anchor="ls")[1]          # negatif: rakam üstü
                ocap = of.getbbox("0", anchor="ls")[1]
                obase = P["baseline"] + pcap - round(osz * O.get("gap_ratio", 0.38))
                ox, nx = c - ow / 2, c - nw / 2
                place = "ustte"
                lcap = lf.getbbox("0", anchor="ls")[1]
                L = {**L, "baseline": round(obase + ocap - L["size"] * L.get("gap_ratio", 0.42))}
                top_limit = slot.get("top_limit")
                if top_limit is not None and L["baseline"] + lcap < top_limit:
                    raise TemplateError(f"Fiyat bloğu yukarı taşıyor: etiket üstü {L['baseline'] + lcap} < sınır {top_limit}")
            draw_text_line(draw, (ox, obase), otxt, of, ocol, otr)
            dig = of.getbbox("0", anchor="ls")
            sy = obase + dig[1] * O.get("strike_at", 0.42)
            draw.line([(ox - 3, sy), (ox + ow + 3, sy)], fill=ocol, width=max(2, round(osz * O.get("strike_w", 0.055))))
            ink_top = min(ink_top, obase + of.getbbox(otxt, anchor="ls")[1])
            texts.append(f"~{otxt}~")
            draw_text_line(draw, (nx, P["baseline"]), ptxt, pf_font, pc, ptr)
            ink_top = min(ink_top, P["baseline"] + pf_font.getbbox(ptxt, anchor="ls")[1])
            texts.append(ptxt)
            report.append({"slot": "eski_fiyat", "yerlesim": place})
            lab = str(o.get("label", "")).strip()
            if lab:
                fonts.check_glyphs(L["font"], lab)
                ltr = fonts.tracking(L["font"], L["size"], L.get("tracking"))
                lw = text_width(lf, lab, ltr)
                draw_text_line(draw, (c - lw / 2, L["baseline"]), lab, lf, lc, ltr)
                ink_top = min(ink_top, L["baseline"] + lf.getbbox(lab, anchor="ls")[1])
                texts.insert(-2, lab)
            L = L0
            continue
        rows = [(str(o.get("label", "")).strip(), L, lf, lc, L["baseline"]), (ptxt, P, pf_font, pc, P["baseline"])]
        if stxt:
            sf = fonts.get(S.get("font", L["font"]), S.get("size", L["size"]))
            rows.append((stxt, S, sf, color(S.get("color", L["color"]), T["colors"]),
                         P["baseline"] + S.get("baseline_offset", round(L["size"] * 1.5))))
        for txt, st, f, col, base in rows:
            if not txt:
                continue
            fonts.check_glyphs(st.get("font", L["font"]), txt)
            fkey = st.get("font", L["font"])
            tr = fonts.tracking(fkey, st.get("size", L["size"]), st.get("tracking"))
            tw = text_width(f, txt, tr)
            if tw / 2 > half_limit:
                raise TemplateError(f"Fiyat kolonu taşıyor: {txt!r} ({tw:.0f}px > {2 * half_limit:.0f}px)")
            draw_text_line(draw, (c - tw / 2, base), txt, f, col, tr)
            ink_top = min(ink_top, base + f.getbbox(txt, anchor="ls")[1])
            last_base = max(last_base, base)
            texts.append(txt)
    bx, by, bw, bh = slot["box"]
    if last_base > by + bh:
        raise TemplateError(f"Fiyat bloğu alanın altına taşıyor (baseline {last_base} > {by + bh})")
    if len(opts) == 2 and slot.get("divider"):
        d = slot["divider"]
        dx = d.get("x", cx0)
        draw.line([(dx, ink_top), (dx, last_base)], fill=color(d.get("color", "#FFFFFFD9"), T["colors"]),
                  width=d.get("width", 2))
    report.append({"slot": "price_block", "mode": mode, "text": " | ".join(texts)})


def render_text(canvas, slot, data, T, fonts, report):
    if "baseline" in slot:
        return render_text_baseline(canvas, slot, data, T, fonts, report)
    text = str(data.get(slot["field"], "")).strip()
    if not text:
        return
    fonts.check_glyphs(slot["font"], text)
    x, y, w, h = slot["box"]
    size, min_size = slot["size"], slot.get("min_size", slot["size"])
    lh_mult, max_lines = slot.get("line_height", 1.2), slot.get("max_lines", 1)
    while size >= min_size:
        font = fonts.get(slot["font"], size)
        tr = slot.get("tracking", 0) * size / 1000
        lines = wrap(font, text, w, max_lines, tr)
        if lines:
            asc, desc = font.getmetrics()
            lh = size * lh_mult
            block_h = (len(lines) - 1) * lh + asc + desc
            if block_h <= h:
                break
        size -= 1
    else:
        raise TemplateError(
            f"'{slot['field']}' kutuya sığmıyor (min {min_size}px, {max_lines} satır): {text!r}")
    draw = ImageDraw.Draw(canvas)
    valign = slot.get("valign", "top")
    top = y if valign == "top" else y + (h - block_h) / 2 if valign == "middle" else y + h - block_h
    fill = color(slot["color"], T["colors"])
    for i, ln in enumerate(lines):
        lx = align_x(slot["box"], text_width(font, ln, tr), slot.get("align", "left"))
        draw_text_line(draw, (lx, top + asc + i * lh), ln, font, fill, tr)
    report.append({"slot": slot["field"], "font_px": size, "lines": lines,
                   "shrunk": size < slot["size"]})


def render_price(canvas, slot, data, T, fonts, report):
    """Fiyat alanı. mode: current (güncel fiyat, opsiyonel üstü çizili eski fiyat) | installment (N x taksit)."""
    new = data.get("price_new")
    if new is None:
        raise TemplateError("price_new verisi yok — fiyatlı varyant için zorunlu")
    old = data.get("price_old")
    pf = T.get("price_format", {})
    mode = slot.get("mode", "current")
    parts = []  # (tür, metin, stil, sonraki boşluk)
    if mode == "installment":
        ins = slot["installment"]
        n = ins.get("count", 3)
        amount = data.get("installment_amount")
        if amount is None:  # taksit tutarı verilmediyse: fiyat / N, yukarı yuvarla
            amount = -(-new // n) if ins.get("rounding", "ceil") == "ceil" else round(new / n)
        gap = ins.get("gap", 14)
        if ins.get("prefix"):
            parts.append(("prefix", ins["prefix"].format(count=n), ins["style"], gap))
        parts.append(("new", fmt_price(amount, pf), slot["new"], gap if ins.get("suffix") else 0))
        if ins.get("suffix"):
            parts.append(("suffix", ins["suffix"].format(count=n), ins["style"], 0))
    elif mode == "current":
        if old and old > new and slot.get("show_old", False):
            parts.append(("old", fmt_price(old, pf), slot["old"], slot.get("gap", 24)))
        parts.append(("new", fmt_price(new, pf), slot["new"], 0))
    else:
        raise TemplateError(f"Bilinmeyen fiyat modu: {mode}")
    measured = []
    for kind, s, st, gap in parts:
        fonts.check_glyphs(st["font"], s)
        f = fonts.get(st["font"], st["size"])
        measured.append((kind, s, st, f, f.getlength(s), gap))
    draw = ImageDraw.Draw(canvas)
    x, y, w, h = slot["box"]
    if slot.get("layout", "inline") != "inline":
        raise TemplateError("Şu an yalnızca inline fiyat düzeni destekleniyor")
    total = sum(m[4] + m[5] for m in measured)
    if total > w:
        raise TemplateError(f"Fiyat kutuya sığmıyor ({total:.0f}px > {w}px)")
    # görsel (glif) yüksekliğine göre dikey ortalama — font metriklerindeki boşluklar hesaba girmez
    vis_top = min(m[3].getbbox(m[1], anchor="ls")[1] for m in measured)
    vis_bot = max(m[3].getbbox(m[1], anchor="ls")[3] for m in measured)
    if vis_bot - vis_top > h:
        raise TemplateError(f"Fiyat yüksekliği kutuyu aşıyor ({vis_bot - vis_top}px > {h}px)")
    base = y + (h - (vis_bot - vis_top)) / 2 - vis_top
    cx = align_x(slot["box"], total, slot.get("align", "center"))
    for kind, s, st, f, tw, gap in measured:
        fill = color(st["color"], T["colors"])
        draw.text((cx, base), s, font=f, fill=fill, anchor="ls")
        if st.get("strike"):
            top = f.getbbox("0", anchor="ls")[1]
            sy = base + top * 0.45
            draw.line([(cx - 2, sy), (cx + tw + 2, sy)], fill=fill, width=max(2, round(st["size"] * 0.06)))
        cx += tw + gap
    report.append({"slot": "price", "mode": mode, "text": " ".join(m[1] for m in measured)})


def line_ink(font, text, tracking_px, stroke=0, word_space=0):
    """Harf aralıklı satırın pen x=0, baseline=0'a göre mürekkep sınırları (x0, top, x1, bottom) ve ilerlemesi."""
    if not tracking_px and not word_space:
        b = font.getbbox(text, anchor="ls", stroke_width=stroke)
        return b, font.getlength(text)
    if getattr(font, "kern_on", False):
        x0 = x1 = None
        top = bot = 0
        extra = 0.0
        for i, ch in enumerate(text):
            px = kern_x(font, text, i) + extra
            b = font.getbbox(ch, anchor="ls", stroke_width=stroke)
            if b[2] > b[0]:
                x0 = px + b[0] if x0 is None else min(x0, px + b[0])
                x1 = px + b[2] if x1 is None else max(x1, px + b[2])
                top, bot = min(top, b[1]), max(bot, b[3])
            extra += tracking_px + (word_space if ch == " " else 0)
        return (x0 or 0, top, x1 or 0, bot), font.getlength(text) + extra - tracking_px
    x, x0, x1, top, bot = 0.0, None, None, 0, 0
    for ch in text:
        b = font.getbbox(ch, anchor="ls", stroke_width=stroke)
        if b[2] > b[0]:
            x0 = x + b[0] if x0 is None else min(x0, x + b[0])
            x1 = x + b[2] if x1 is None else max(x1, x + b[2])
            top, bot = min(top, b[1]), max(bot, b[3])
        x += font.getlength(ch) + tracking_px + (word_space if ch == " " else 0)
    return (x0 or 0, top, x1 or 0, bot), x - tracking_px


def split_runs(slot, data):
    """text_runs verisi: her koşu kendi alanından; yoksa slot["split"] ile tek alandan bölünür
    (ör. "0,70 ct Tektaş" -> ["0,70 ct", "Tektaş"]). Eşleşmezse tüm metin son koşuya gider."""
    import re
    runs = slot["runs"]
    vals = [str(data.get(r["field"], "")).strip() for r in runs]
    sp = slot.get("split")
    if not any(vals) and sp and str(data.get(sp["from"], "")).strip():
        src = " ".join(str(data[sp["from"]]).split())
        m = re.match(sp["pattern"], src)
        vals = [g.strip() for g in m.groups()] if m else [""] * (len(runs) - 1) + [src]
    return vals


def render_text_runs(canvas, slot, data, T, fonts, report):
    """Tek satır, karışık font: koşular (ör. ince '0,70 ct' + kalın 'Tektaş') ortak baseline'da yan yana.
    Satır mürekkebi center_x'e ortalanır; box genişliğini aşarsa tüm koşular aynı oranda küçülür (min_scale)."""
    vals = split_runs(slot, data)
    present = [(r, v) for r, v in zip(slot["runs"], vals) if v]
    if not present:
        if slot.get("required", True):
            raise TemplateError(f"Zorunlu metin boş: {', '.join(r['field'] for r in slot['runs'])}")
        return
    x, y, w, h = slot["box"]

    def layout(k):
        items, pen = [], 0.0
        for i, (r, v) in enumerate(present):
            size = max(8, round(r["size"] * k))
            f = fonts.get(r["font"], size)
            tr = fonts.tracking(r["font"], size, r.get("tracking"))
            st = fonts.stroke(r["font"], size)
            ws = fonts.word_space(r["font"], size)
            if i:
                pen += slot.get("gap", 0) * k
            (ix0, it, ix1, ib), adv = line_ink(f, v, tr, st, ws)
            items.append({"pen": pen, "font": f, "tr": tr, "st": st, "ws": ws, "text": v,
                          "ink": (pen + ix0, pen + ix1), "size": size, "run": r})
            pen += adv
        x0 = min(i["ink"][0] for i in items)
        x1 = max(i["ink"][1] for i in items)
        return items, x0, x1

    for r, v in present:
        fonts.check_glyphs(r["font"], v)
    k = 1.0
    items, x0, x1 = layout(k)
    if x1 - x0 > w:
        k = w / (x1 - x0)
        if k < slot.get("min_scale", 0.7):
            raise TemplateError(f"Ürün adı çok uzun: {' '.join(vals)!r} — %{round((1 - k) * 100)} küçülme gerekiyor, "
                                f"izin verilen en fazla %{round((1 - slot.get('min_scale', 0.7)) * 100)}")
        while True:
            items, x0, x1 = layout(k)
            if x1 - x0 <= w or k < 0.3:
                break
            k -= 0.005
    cx = slot.get("center_x", x + w / 2)
    off = cx - (x0 + x1) / 2
    draw = ImageDraw.Draw(canvas)
    for it in items:
        col = color(it["run"].get("color", slot.get("color", "white")), T["colors"])
        draw_text_line(draw, (off + it["pen"], slot["baseline"]), it["text"], it["font"], col, it["tr"], it["st"],
                       it["ws"])
    report.append({"slot": slot.get("field", "text_runs"), "olcek": round(k, 3), "metin": vals,
                   "boyutlar": [it["size"] for it in items], "ink_x": [round(off + x0), round(off + x1)]})


def render_price_row(canvas, slot, data, T, fonts, report):
    """Tek satır fiyat: [eski fiyat (üstü çizili)] + boşluk + [güncel fiyat]. Grup mürekkebi center_x'e ortalanır.
    old_price yoksa veya güncel fiyattan büyük değilse yalnız güncel fiyat ortalanır."""
    price, old = data.get("price"), data.get("old_price")
    if price is None:
        if slot.get("required", True):
            raise TemplateError("Fiyat (price) eksik")
        return
    pf = T.get("price_format", {})
    show_old = old is not None and float(old) > float(price)
    if old is not None and not show_old:
        report.append({"uyari": f"old_price ({old}) güncel fiyattan büyük değil — eski fiyat gösterilmedi"})
    x, y, w, h = slot["box"]

    def layout(k):
        parts = []
        specs = ([("old", slot["old"], old)] if show_old else []) + [("current", slot["current"], price)]
        pen = 0.0
        for i, (role, S, amount) in enumerate(specs):
            size = max(8, round(S["size"] * k))
            f = fonts.get(S["font"], size)
            tr = fonts.tracking(S["font"], size, S.get("tracking"))
            st = fonts.stroke(S["font"], size)
            txt = fmt_price(amount, {**pf, "pattern": S["pattern"]} if S.get("pattern") else pf)  # ör. "{amount} TL yerine"
            (ix0, it, ix1, ib), adv = line_ink(f, txt, tr, st)
            if i:
                pen += slot["gap"] * k - ix0  # mürekkep-mürekkep boşluğu
            parts.append({"role": role, "S": S, "f": f, "tr": tr, "st": st, "txt": txt, "pen": pen,
                          "ink": (pen + ix0, pen + ix1), "top": it, "size": size})
            pen += ix1
        return parts, parts[0]["ink"][0], parts[-1]["ink"][1]

    k = 1.0
    parts, x0, x1 = layout(k)
    if x1 - x0 > w:
        k = w / (x1 - x0)
        if k < slot.get("min_scale", 0.75):
            raise TemplateError(f"Fiyat satırı sığmıyor (%{round((1 - k) * 100)} küçülme gerekir)")
        while True:
            parts, x0, x1 = layout(k)
            if x1 - x0 <= w or k < 0.3:
                break
            k -= 0.005
    off = slot["center_x"] - (x0 + x1) / 2
    draw = ImageDraw.Draw(canvas)
    for p in parts:
        S = p["S"]
        base = S.get("baseline", slot["baseline"])
        col = color(S.get("color", "white"), T["colors"])
        draw_text_line(draw, (off + p["pen"], base), p["txt"], p["f"], col, p["tr"], p["st"])
        if p["role"] == "old" and S.get("strike"):
            st = S["strike"]
            ink_h = -p["f"].getbbox("0", anchor="ls")[1]  # rakam yüksekliği
            cy = base - st.get("at", 0.5) * ink_h
            th = st.get("width_ratio", 0.116) * ink_h
            sx0, sx1 = off + p["ink"][0] + st.get("pad_l", 0), off + p["ink"][1] + st.get("pad_r", 1)
            ss = 4  # alt piksel kalınlık için süper örnekleme
            L = Image.new("L", (int((sx1 - sx0 + 4) * ss), int((th + 4) * ss)), 0)
            ImageDraw.Draw(L).rectangle([2 * ss, 2 * ss, (sx1 - sx0 + 2) * ss - 1, (th + 2) * ss - 1], fill=255)
            L = L.resize((int(sx1 - sx0 + 4), int(th + 4)), Image.LANCZOS)
            ox, oy = sx0 - 2, cy - th / 2 - 2
            lay = Image.new("RGBA", L.size, color(st.get("color", "red"), T["colors"]))
            lay.putalpha(L)
            canvas.alpha_composite(lay, (round(ox), round(oy)))
        if S.get("underline"):  # altı çizgi (Zen: güncel fiyatın altında kırmızı çizgi), mürekkep genişliğinde
            u = S["underline"]
            ux0 = round(off + p["ink"][0] + u.get("pad_l", 0))
            ux1 = round(off + p["ink"][1] + u.get("pad_r", 0))
            uy = round(base + u.get("y", 8) * p["size"] / S["size"])
            th = max(1, round(u.get("kalinlik", 3) * p["size"] / S["size"]))
            draw.rectangle([ux0, uy, ux1, uy + th - 1], fill=color(u.get("color", "red"), T["colors"]))
    report.append({"slot": "price_row", "olcek": round(k, 3), "metin": [p["txt"] for p in parts],
                   "ink_x": [round(off + x0), round(off + x1)]})


def render_badge(canvas, slot, data, T, fonts, report):
    text = str(data.get(slot["field"], "")).strip()
    if not text:
        return
    fonts.check_glyphs(slot["font"], text.replace("\n", ""))
    x, y, w, h = slot["box"]
    layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    fill = color(slot["fill"], T["colors"])
    if slot.get("shape", "pill") == "circle":
        d.ellipse([x, y, x + w, y + h], fill=fill)
    else:
        d.rounded_rectangle([x, y, x + w, y + h], radius=slot.get("radius", h // 2), fill=fill)
    canvas.alpha_composite(layer)
    if slot.get("wrap") == "first_space" and " " in text:
        text = text.replace(" ", "\n", 1)
    lines = text.split("\n")
    size = slot["size"]
    while size >= slot.get("min_size", size):
        f = fonts.get(slot["font"], size)
        tr = slot.get("tracking", 0) * size / 1000
        if max(text_width(f, ln, tr) for ln in lines) <= w * slot.get("max_fill", 0.82):
            break
        size -= 1
    else:
        raise TemplateError(f"Badge metni sığmıyor: {text!r}")
    lh = size * slot.get("line_height", 1.05)
    first_top = f.getbbox(lines[0], anchor="ls")[1]
    last_bot = f.getbbox(lines[-1], anchor="ls")[3]
    block = (len(lines) - 1) * lh + (last_bot - first_top)
    base0 = y + (h - block) / 2 - first_top + slot.get("nudge_y", 0)
    draw = ImageDraw.Draw(canvas)
    tc = color(slot["color"], T["colors"])
    for i, ln in enumerate(lines):
        lx = x + (w - text_width(f, ln, tr)) / 2
        draw_text_line(draw, (lx, base0 + i * lh), ln, f, tc, tr)
    report.append({"slot": "badge", "font_px": size})


def pick_logo(canvas, slot, assets):
    """Logo slotu: kutunun altındaki zeminin parlaklığına göre koyu/açık varyant seçer."""
    x, y, w, h = slot["box"]
    forced = slot.get("variant", "auto")
    if forced in ("dark", "light"):
        lum = None
        key = f"logo_{forced}"
    else:
        lum = round(sum(canvas.crop((x, y, x + w, y + h)).convert("L").getdata()) / (w * h * 255), 2)
        key = "logo_dark" if lum >= slot.get("threshold", 0.55) else "logo_light"
    if key not in assets:  # tek varyant verildiyse onu kullan
        key = next((k for k in ("logo_dark", "logo_light", "logo") if k in assets), key)
    return key, lum


def render_image(canvas, slot, assets, report):
    key = slot["field"]
    if key == "logo":
        key, lum = pick_logo(canvas, slot, assets)
        report.append({"slot": "logo", "variant": key, "zemin_parlaklik": lum})
    if key not in assets:
        if slot.get("required", False):
            raise TemplateError(f"Zorunlu görsel eksik: {key}")
        return
    img = assets[key].convert("RGBA")
    x, y, w, h = slot["box"]
    fit = slot.get("fit", "contain")
    if fit == "cover":
        k = max(w / img.width, h / img.height)
    else:
        k = min(w / img.width, h / img.height)
    nw, nh = round(img.width * k), round(img.height * k)
    img = img.resize((nw, nh), Image.LANCZOS)
    if fit == "cover":
        l, t = (nw - w) // 2, (nh - h) // 2
        img, nw, nh = img.crop((l, t, l + w, t + h)), w, h
    ax = {"left": x, "center": x + (w - nw) // 2, "right": x + w - nw}[slot.get("align", "center")]
    ay = {"top": y, "middle": y + (h - nh) // 2, "bottom": y + h - nh}[slot.get("valign", "middle")]
    canvas.alpha_composite(img, (int(ax), int(ay)))
    report.append({"slot": key, "placed": [int(ax), int(ay), nw, nh]})


def render_rect(canvas, slot, T):
    x, y, w, h = slot["box"]
    layer = fill_image((w, h), slot["fill"], T["colors"])
    if slot.get("radius"):
        mask = Image.new("L", (w, h), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, w, h], radius=slot["radius"], fill=255)
        layer.putalpha(Image.composite(layer.getchannel("A"), mask, mask))
    canvas.alpha_composite(layer, (x, y))


# ---------------------------------------------------------------- doğrulama + debug
def validate(T, fmt):
    """Canvas taşması her zaman hata. Safe zone ihlali: strict_safe_zone (varsayılan True) ise hata, değilse uyarı."""
    spec = T["formats"][fmt]
    W, H = CANVAS[fmt]
    errs, warns = [], []
    sz = SAFE_ZONES.get(fmt)
    for s in spec["slots"]:
        x, y, w, h = s["box"]
        name = s.get("field", s["type"])
        if x < 0 or y < 0 or x + w > W or y + h > H:
            errs.append(f"{name}: canvas dışına taşıyor {s['box']}")
        is_critical = s.get("critical", s["type"] in CRITICAL_TYPES or name.startswith("logo"))
        if sz and is_critical:
            over = {"üst": sz["top"] - y, "alt": (y + h) - (H - sz["bottom"]),
                    "sol": sz["left"] - x, "sağ": (x + w) - (W - sz["right"])}
            over = {k: v for k, v in over.items() if v > 0}
            if over:
                (errs if T.get("strict_safe_zone", True) else warns).append(
                    f"{name}: 9:16 safe zone dışında ({', '.join(f'{k} {v}px' for k, v in over.items())})")
    if errs:
        raise TemplateError("Template doğrulama hatası:\n  - " + "\n  - ".join(errs))
    return warns


def draw_debug(canvas, T, fmt):
    W, H = canvas.size
    ov = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    sz = SAFE_ZONES.get(fmt)
    if sz:
        red = (220, 40, 40, 70)
        d.rectangle([0, 0, W, sz["top"]], fill=red)
        d.rectangle([0, H - sz["bottom"], W, H], fill=red)
        d.rectangle([0, sz["top"], sz["left"], H - sz["bottom"]], fill=red)
        d.rectangle([W - sz["right"], sz["top"], W, H - sz["bottom"]], fill=red)
    lab = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 18)
    palette = {"text": (0, 150, 255), "text_runs": (0, 150, 255), "price": (255, 140, 0),
               "price_row": (255, 140, 0), "badge": (200, 0, 200),
               "image": (0, 170, 90), "rect": (140, 140, 140)}
    for s in T["formats"][fmt]["slots"]:
        if s["type"] == "rect":
            continue
        x, y, w, h = s["box"]
        c = palette.get(s["type"], (0, 0, 0))
        d.rectangle([x, y, x + w, y + h], outline=(*c, 255), width=3)
        label = f"{s.get('field', s['type'])} {w}×{h} @({x},{y})"
        if s["type"] in ("text",):
            label += f" · {s['size']}px"
        tw = d.textlength(label, font=lab)
        ly = y - 24 if y >= 24 else y + h  # etiket kutunun üstünde, içeriği örtmesin
        lx = min(x, W - tw - 10)
        d.rectangle([lx, ly, lx + tw + 10, ly + 24], fill=(*c, 220))
        d.text((lx + 5, ly + 2), label, font=lab, fill=(255, 255, 255, 255))
    canvas.alpha_composite(ov)


# ---------------------------------------------------------------- ana akış
def apply_variant(T: dict, variant: str | None) -> dict:
    """Varyant yalnızca fiyat alanını değiştirir: {"price": {...override}} veya {"price": null} (alan kalkar)."""
    variants = T.get("variants", {})
    if not variant:
        variant = T.get("default_variant")
    if not variant:
        return T
    if variant not in variants:
        raise TemplateError(f"Varyant yok: {variant} (mevcut: {', '.join(variants)})")
    ov = variants[variant].get("price", {})
    T2 = json.loads(json.dumps(T))
    for spec in T2["formats"].values():
        slots = []
        for s in spec["slots"]:
            if s["type"] in ("price", "price_block", "price_row"):
                if ov is None:
                    continue
                s = {**s, **ov}
            slots.append(s)
        spec["slots"] = slots
    return T2


def _cap_h(font):
    return -font.getbbox("H", anchor="ls")[1]


def resolve_groups(slots, data, fonts, report):
    """Aynı "group" değerini taşıyan baseline metin slotlarını birlikte çözer (ör. kampanya başlığı):
    - Boş satırlar düşer; hepsi boşsa ve group_required ise hata.
    - Uzun metin: tüm satırlar AYNI oranda küçülür (hiyerarşi korunur), alt sınır min_scale (varsayılan 0.7).
    - Tek satır kaldıysa: satırların büyük harf orta noktalarının ortalamasına dikey ortalanır."""
    groups = {}
    for i, s in enumerate(slots):
        if s.get("group"):
            groups.setdefault(s["group"], []).append(i)
    if not groups:
        return slots
    out = list(slots)
    drop = set()
    for g, idx in groups.items():
        members = [slots[i] for i in idx]
        present = [(i, s, str(data.get(s["field"], "")).strip()) for i, s in zip(idx, members)
                   if str(data.get(s["field"], "")).strip()]
        if not present:
            if any(s.get("group_required") for s in members):
                raise TemplateError(f"'{g}' için en az bir satır gerekli ({', '.join(s['field'] for s in members)})")
            drop.update(idx)
            continue
        scales = []
        for i, s, text in present:
            fonts.check_glyphs(s["font"], text)
            f = fonts.get(s["font"], s["size"])
            tw = text_width(f, text, fonts.tracking(s["font"], s["size"], s.get("tracking")))
            scales.append(min(1.0, s["box"][2] / tw))
        k = min(scales)
        min_scale = min(s.get("min_scale", 0.7) for s in members)
        if k < min_scale:
            worst = present[scales.index(k)]
            raise TemplateError(
                f"'{worst[1]['field']}' çok uzun: {worst[2]!r} ({len(worst[2])} karakter) — "
                f"%{round((1 - k) * 100)} küçülmesi gerekiyor, izin verilen en fazla %{round((1 - min_scale) * 100)}. "
                f"Metni kısalt veya iki satıra böl.")
        new = {}
        for i, s, text in present:
            size = max(8, int(s["size"] * k))
            while size > 8:  # tamsayı yuvarlama sonrası genişlik garantisi
                f = fonts.get(s["font"], size)
                if text_width(f, text, fonts.tracking(s["font"], size, s.get("tracking"))) <= s["box"][2]:
                    break
                size -= 1
            new[i] = {**s, "size": size, "min_size": size, "required": False}
        if len(present) == 1 and len(members) > 1:
            mids = [m["baseline"] - _cap_h(fonts.get(m["font"], m["size"])) / 2 for m in members]
            mid = sum(mids) / len(mids)
            i = present[0][0]
            new[i]["baseline"] = round(mid + _cap_h(fonts.get(new[i]["font"], new[i]["size"])) / 2)
        for i in idx:
            if i in new:
                out[i] = new[i]
            else:
                drop.add(i)
        report.append({"slot": g, "satir": len(present), "olcek": round(k, 3),
                       "boyutlar": {new[i]["field"]: new[i]["size"] for i in new}})
    return [x for j, x in enumerate(out) if j not in drop]


def sablon_assetleri(T: dict, data: dict) -> dict:
    """Şablon asset'leri + işe göre seçilen sabit görsel varyantı (asset_secimi).
    Örn. kırmızı kutu: {"alan": "kirmizi_kutu", "varsayilan": "son90",
                        "secenekler": {"son90": {}, "son10": {"kutu_4x5": "firsat/kutu10_4x5.png", ...}}}
    Seçenek yalnız listedeki değerlerden biri olabilir; görünüm, konum ve boyut aynı kalır."""
    out = dict(T.get("assets", {}))
    sec = T.get("asset_secimi")
    if sec:
        deger = (data or {}).get(sec["alan"]) or sec.get("varsayilan")
        if not deger:  # varsayılanı olmayan seçim zorunludur (Zen/DD rozeti: sitede rozet yok, iş bazında seçilir)
            raise TemplateError(f"{sec['alan']} seçilmedi; seçenekler: {', '.join(sec['secenekler'])}")
        if deger not in sec["secenekler"]:
            raise TemplateError(f"{sec['alan']}: '{deger}' geçersiz; seçenekler: {', '.join(sec['secenekler'])}")
        for k, v in sec["secenekler"][deger].items():
            if v is None:  # ör. rozetsiz: o sabit görsel hiç basılmaz
                out.pop(k, None)
            else:
                out[k] = v
    return out


def sabit_veri(T: dict, data: dict) -> dict:
    """İş verisine şablonun sabit metinleri ("sabit_veri", ör. Zen sloganı) ve tek alandan bölünen alanlar
    ("veri_bol": {"from", "pattern", "fields"}) eklenir; işte verilen değer her zaman önceliklidir."""
    import re
    d = {**T.get("sabit_veri", {}), **(data or {})}
    for vb in T.get("veri_bol", []):
        if any(str(d.get(f, "")).strip() for f in vb["fields"]):
            continue
        src = " ".join(str(d.get(vb["from"], "")).split())
        m = re.match(vb["pattern"], src) if src else None
        if m:
            for f, v in zip(vb["fields"], m.groups()):
                d[f] = (v or "").strip()
        elif src:
            d[vb["fields"][-1]] = src
    return d


def render(T: dict, fmt: str, data: dict, assets: dict, base: Path, debug=False, overlay=False, variant=None):
    T = apply_variant(T, variant)
    if fmt not in T["formats"]:
        raise TemplateError(f"Template'te {fmt} formatı yok")
    if T.get("sabit_veri") or T.get("veri_bol"):
        data = sabit_veri(T, data)
    warnings = validate(T, fmt)
    assets = dict(assets)
    for key, rel in sablon_assetleri(T, data).items():  # marka sabitleri (logo vb.) template'ten gelir
        if key not in assets:
            p = Path(rel) if Path(rel).is_absolute() else base / rel
            if not p.exists():
                raise TemplateError(f"Marka asset'i bulunamadı: {key} -> {p}")
            assets[key] = Image.open(p)
    W, H = CANVAS[fmt]
    spec = T["formats"][fmt]
    fonts = Fonts(T["fonts"], base)
    if overlay:  # video için şeffaf katman: arka plan ve ürün yok, sadece sabit asset'ler
        canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    elif "background" in assets or spec.get("background_image") in assets:
        canvas = Image.new("RGBA", (W, H))
        key = "background" if "background" in assets else spec["background_image"]  # şablonun varsayılan zemini
        render_image(canvas, {"field": key, "box": [0, 0, W, H], "fit": "cover"}, assets, [])
    else:
        canvas = fill_image((W, H), spec["background"], T["colors"])
    report = [{"uyari": w} for w in warnings]
    for s in resolve_groups(spec["slots"], data, fonts, report):
        t = s["type"]
        if overlay and (t == "rect" and not (s.get("overlay") or s.get("overlay_only"))
                        or t == "image" and s["field"] == "product"):
            continue
        if not overlay and s.get("overlay_only"):  # sadece videoda okunurluk için scrim
            continue
        if t == "rect":
            render_rect(canvas, s, T)
        elif t == "image":
            if overlay and s["field"] == "logo":  # videoda zemin bilinmez: template'teki sabit varyant
                s = {**s, "variant": s.get("overlay_variant", "light")}
            render_image(canvas, s, assets, report)
        elif t == "text":
            render_text(canvas, s, data, T, fonts, report)
        elif t == "price":
            render_price(canvas, s, data, T, fonts, report)
        elif t == "price_block":
            render_price_block(canvas, s, data, T, fonts, report)
        elif t == "badge":
            render_badge(canvas, s, data, T, fonts, report)
        elif t == "text_runs":
            render_text_runs(canvas, s, data, T, fonts, report)
        elif t == "price_row":
            render_price_row(canvas, s, data, T, fonts, report)
        else:
            raise TemplateError(f"Bilinmeyen slot tipi: {t}")
    if debug:
        draw_debug(canvas, T, fmt)
    return canvas, report


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--template", required=True)
    ap.add_argument("--format", required=True, choices=list(CANVAS))
    ap.add_argument("--data", required=True)
    ap.add_argument("--asset", action="append", default=[], help="alan=dosya (product, logo_dark, background…)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--debug", action="store_true")
    ap.add_argument("--overlay", action="store_true")
    ap.add_argument("--variant", help="fiyat varyantı: guncel | taksit | fiyatsiz")
    a = ap.parse_args()
    tpath = Path(a.template)
    T = json.loads(tpath.read_text(encoding="utf-8"))
    data = json.loads(Path(a.data).read_text(encoding="utf-8"))
    assets = {}
    for kv in a.asset:
        k, v = kv.split("=", 1)
        assets[k] = Image.open(v)
    try:
        img, report = render(T, a.format, data, assets, tpath.parent, a.debug, a.overlay, a.variant)
    except TemplateError as e:
        print(f"HATA: {e}", file=sys.stderr)
        sys.exit(2)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    (img if a.overlay else img.convert("RGB")).save(out)
    print(json.dumps({"out": str(out), "size": img.size, "report": report}, ensure_ascii=False))


if __name__ == "__main__":
    main()
