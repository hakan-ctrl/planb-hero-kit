"""Geçici: ZonaPro-Regular.ttf (06_Fontlar) Türkçe Ş ş İ ı içermiyor; aynı fontun kendi parçalarıyla
(S/s + cedilla, I + i'nin noktası, i'nin gövdesi) bu dört glif eklenir. Tam Zona Pro Regular gelince bu dosya
yerine o kullanılır. Ğ ğ eklenmez (fontta breve yok): kullanılırsa render glif hatası verir.
  python zona_regular_tr.py  ->  ../fonts/ZonaPro-Regular-TR.ttf"""
from pathlib import Path

from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

F = Path(__file__).resolve().parent.parent / "fonts"
t = TTFont(F / "ZonaPro-Regular.ttf")
gs = t.getGlyphSet()
glyf, hmtx, cmap = t["glyf"], t["hmtx"], t.getBestCmap()


def contours(name):
    rp = RecordingPen()
    gs[name].draw(rp)
    out, cur = [], []
    for op, args in rp.value:
        cur.append((op, args))
        if op in ("closePath", "endPath"):
            out.append(cur); cur = []
    return out


def bbox(cs):
    xs = [p[0] for c in cs for op, args in c for p in args]
    ys = [p[1] for c in cs for op, args in c for p in args]
    return min(xs), min(ys), max(xs), max(ys)


def build(parts):
    """parts: [(contour_list, dx, dy)] -> TT glyph"""
    pen = TTGlyphPen(gs)
    for cs, dx, dy in parts:
        tp = TransformPen(pen, (1, 0, 0, 1, dx, dy))
        for c in cs:
            for op, args in c:
                getattr(tp, op)(*args)
    return pen.glyph()


def add(name, uni, glyph, adv_from):
    order = t.getGlyphOrder()
    if name not in order:
        t.setGlyphOrder(order + [name])
    glyf[name] = glyph
    glyph.recalcBounds(glyf)
    hmtx[name] = (hmtx[adv_from][0], glyph.xMin if hasattr(glyph, "xMin") else 0)
    for tb in t["cmap"].tables:
        if tb.isUnicode():
            tb.cmap[uni] = name


ced = contours("cedilla")
cb = bbox(ced)
for base, comp, nm, uni in (("C", "Ccedilla", "Scedilla", 0x15E), ("c", "ccedilla", "scedilla", 0x15F)):
    full, plain = contours(comp), contours(base)
    # Ç tek kontur (sedil gövdeye kaynamış): sedilin yeri Ç'nin taban çizgisi altındaki noktalarından ölçülür
    alt = [p for c in full for op, args in c for p in args if p[1] < -2]
    ax = (min(p[0] for p in alt) + max(p[0] for p in alt)) / 2
    Cb, Sb = bbox(plain), bbox(contours(cmap[ord(nm[0])]))
    off = ax - (Cb[0] + Cb[2]) / 2          # sedil merkezinin harf merkezine göre kayması
    dx = (Sb[0] + Sb[2]) / 2 + off - (cb[0] + cb[2]) / 2
    dy = min(p[1] for p in alt) - cb[1]
    add(nm, uni, build([(contours(cmap[ord(nm[0])]), 0, 0), (ced, dx, dy)]), cmap[ord(nm[0])])
ic = contours("i")
ic.sort(key=lambda c: bbox([c])[1])
stem, dot = ic[0], ic[-1]
add("dotlessi", 0x131, build([([stem], 0, 0)]), "i")
Ib, db, sb = bbox(contours("I")), bbox([dot]), bbox([stem])
gap = db[1] - sb[3]  # i'deki nokta-gövde aralığı, I'nın üstüne aynı aralıkla
dx = (Ib[0] + Ib[2]) / 2 - (db[0] + db[2]) / 2
dy = Ib[3] + gap * 1.15 - db[1]
add("Idotaccent", 0x130, build([(contours("I"), 0, 0), ([dot], dx, dy)]), "I")
t["maxp"].numGlyphs = len(t.getGlyphOrder())
if "post" in t and t["post"].formatType == 2.0:
    t["post"].extraNames = []
t["name"].setName("ZonaPro-Regular-TR (geçici)", 4, 3, 1, 0x409)
t.save(F / "ZonaPro-Regular-TR.ttf")
print(F / "ZonaPro-Regular-TR.ttf")
