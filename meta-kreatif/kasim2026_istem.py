#!/usr/bin/env python3
"""Kasım 2026 · Higgsfield istem kurucu (ajans PROMPT.docx tabanı + ürün grubu açısı + ürüne özel not).

Ajansın istem metni (brands/<marka>/kasim2026/...PROMPT*.md) tek kaynaktır; burada yalnız üç yer değişir:
  1. Referans hiyerarşisi: birden çok ürün görseli (aynı ürünün açıları) + son görsel zemin.
  2. Tuval: 9:16, ürün kadraj genişliğinin ~%55'i (üç format tek master'dan kırpılır).
  3. KAMERA AÇISI: ürün grubuna göre sabit blok (yüzük en ayrıntılı; simetri zorunlu).
Ürüne özel düzeltme --not ile eklenir (taş sayısı, renk, tırnak, gravür vb.); her üretimde yazılması önerilir.

  python kasim2026_istem.py --marka bd|zen|dd --zemin ref|beyaz --grup yuzuk|kolye|kupe|bileklik \
      --not "Centre stone is a 0.15 ct round brilliant in four claw prongs ..." [--cikti istem.txt]

Model: GPT Image 2 (quality high, resolution 4k, aspect 9:16). Referans sırası: ürün görselleri (önden en iyisi
ilk), en sonda marka zemini (DD B beyaz zeminde zemin görseli verilmez).
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).parent / "brands"
KAYNAK = {
    ("bd", "ref"): "blue-diamond/kasim2026/prompt/PROMPT.md",
    ("zen", "ref"): "zen-pirlanta/kasim2026/referans/PROMPT.md",
    ("dd", "ref"): "d-diamond/kasim2026/istemler/PROMPT_bej_zemin_referansli.md",
    ("dd", "beyaz"): "d-diamond/kasim2026/istemler/LUXURY_JEWELLERY_STILL_beyaz_zemin.md",
}

ORTAK_SIMETRI = (
    "SYMMETRY: the composition is perfectly symmetrical about the vertical centre line of the image. "
    "The product's own axis of symmetry sits exactly on that line, left and right halves are mirror images, "
    "nothing is rotated, tilted sideways or turned toward one side.")

ACI = {
    "yuzuk": (
        "CAMERA ANGLE — RING (fixed for the whole series, more important than the angle of the product photos): "
        "a classic, perfectly symmetrical front hero view. The ring stands tilted back about 45 degrees from flat, resting on "
        "the lower back of its band, so the head and the centre stone sit at the TOP of the ring's silhouette and face the "
        "camera squarely; the band's ellipse opens below and behind the head. The ring must not lie flat with the head at "
        "its front edge. "
        "The camera is straight in front of the ring, about 20-25 degrees above it. The band reads as a wide, level, "
        "horizontal ellipse below the head; the left and right shoulders are exact mirror images; the inside of the back "
        "band is visible and any inner engraving or logo reads straight on, centred and level. "
        "Do NOT show: a side or profile view where the band appears as a tall vertical circle, a three-quarter view, "
        "a flat lay, or a top-down view."),
    "kolye": (
        "CAMERA ANGLE — NECKLACE (fixed for the whole series): the pendant faces the camera squarely and lies flat on the "
        "surface, upright, at the centre. The chain leaves the pendant's bail and rises in a symmetrical V toward the top "
        "edge of the frame, both sides equal in angle and length, running out of the frame at the top. Camera straight "
        "in front, about 30 degrees above. Do NOT coil the chain, lay it in a circle, or turn the pendant sideways."),
    "kupe": (
        "CAMERA ANGLE — EARRINGS (fixed for the whole series): the pair stands side by side, front faces toward the "
        "camera, as exact mirror images, evenly spaced about the centre line and at the same height. Camera straight in "
        "front, about 15 degrees above. Do NOT show a single earring, overlap the pair, or turn them sideways."),
    "bileklik": (
        "CAMERA ANGLE — BRACELET (fixed for the whole series): the bracelet lies on the surface forming a closed, level, "
        "horizontal oval, with its main stone or centre motif at the front centre facing the camera. Camera straight in "
        "front, about 30-35 degrees above, so the whole oval is visible and symmetrical. Do NOT drape it, stand it on "
        "edge, or show it as a straight line."),
}
NESNE = {"yuzuk": "ring", "kolye": "necklace", "kupe": "pair of earrings", "bileklik": "bracelet"}

# Zen 8 Ara 2026: AI ürünün arkasına beyaz hale/ışık hüzmesi koyuyor, taş ve pavé ayrıntısını yumuşatıyordu.
ISIK_KILIDI = {
    "zen": (
        "LIGHTING LOCK (follow the agency sample, more important than any lighting idea of your own): the only strong light "
        "in the scene is the soft diagonal light shaft already present in the background image, entering from the upper "
        "right and falling across the back wall; keep it exactly where and how bright it is in the background image. "
        "The wall directly behind and around the product stays the calm, mid-tone warm beige of the background, slightly "
        "darker than the jewellery, so the product stands out by contrast. Do NOT add a backlight, halo, glow, bloom, light "
        "beam, white spotlight, vertical light streak or bright patch behind, above or around the product, and do not "
        "brighten the floor into a white pool. Light the jewellery itself with a soft frontal key from the upper left and "
        "a gentle fill, giving crisp specular highlights on the metal and real fire inside the stones. Overall exposure "
        "matches the background image; nothing is blown out to pure white."),
}
SADAKAT = (
    "PRODUCT FIDELITY CHECK: before finishing, compare the jewellery with the product images stone by stone. Every small "
    "pavé or halo diamond is a separate, crisp, individually set round stone, the same count and spacing as in the product "
    "images, never a blurred, melted or glittery band. Centre-stone shape, facet pattern, size relative to the band, colour "
    "saturation, prong count and prong shape, gallery, band width and band profile match the product images exactly.")


def kur(marka: str, zemin: str, grup: str, notu: str | None) -> str:
    t = (ROOT / KAYNAK[(marka, zemin)]).read_text(encoding="utf-8").replace("**", "")
    t = re.sub(r"[ \t]+\n", "\n", t)
    t = re.sub(r"\n\s*\n", "\n", t).strip()
    if marka != "zen":  # ajans istemi Zen'in bej zemini için yazıldı; BD ve DD'de zemin rengini görsel belirler
        t = t.replace("Use the exact warm ivory-beige background", "Use the exact background")
    nesne = NESNE[grup]
    kapsam = "all uploaded images" if zemin == "beyaz" else "all images except the last one"
    urun = (f"PRODUCT IMAGES ({kapsam}): different views of the same {nesne}. Preserve the actual jewellery's exact "
            "physical design, proportions, gemstones (count, cut, size and colour), settings, prongs, metal tone, "
            "thickness, engravings and logos. Never redesign, reconstruct or modify the product. Use these views only "
            "to understand the product in 3D; do not copy their camera angle, use the CAMERA ANGLE in section 2.")
    t, n = re.subn(r"IMAGE 1 — PRODUCT MASTER:.*?modify the product\.", urun, t, flags=re.S)
    assert n == 1, "ürün paragrafı bulunamadı"
    t = t.replace("IMAGE 2 — BACKGROUND MASTER", "LAST IMAGE — BACKGROUND MASTER")
    t = t.replace("Maintain the exact background from IMAGE 2.", "Maintain the exact background from the last image.")
    t = t.replace("using my two uploaded reference images", "using my uploaded reference images")
    t = t.replace("using my uploaded product reference image.", "using my uploaded product reference images.")
    t = t.replace("- Final output: 5000 × 5000 px, PNG.", "- Final output: vertical 9:16 image at the highest available resolution, PNG.")
    t = t.replace("- Product: Maximum 1000 × 1000 px centered bounding area, excluding shadows and reflections.",
                  "- Product: centered horizontally on the vertical centre line, resting on the floor slightly below the "
                  "vertical center of the frame; the product is about 55% of the frame width, excluding shadows and reflections.")
    t = t.replace("- Preserve original proportions and viewing angle.",
                  f"- {ACI[grup]}\n- {ORTAK_SIMETRI}\n- Preserve the product's real proportions.")
    t = re.sub(r"as a high-quality 5000 × 5000 PNG, with the product contained within the centered maximum 1000 × 1000 pixel area\.",
               "as a high-quality vertical 9:16 PNG, with the product composed as described in section 2.", t)
    keskin = "Keep the jewellery exceptionally sharp, detailed and photorealistic."
    ek = ([ISIK_KILIDI[marka]] if marka in ISIK_KILIDI else []) + [SADAKAT]
    assert keskin in t, "ışık paragrafı bulunamadı"
    t = t.replace(keskin, keskin + "\n" + "\n".join(ek), 1)
    if notu:
        t = t.replace("FINAL PRIORITY",
                      f"7. PRODUCT-SPECIFIC NOTES (follow exactly, they override anything above)\n{notu.strip()}\nFINAL PRIORITY", 1)
    for kalan in ("5000 × 5000", "1000 × 1000", "IMAGE 1", "IMAGE 2"):
        assert kalan not in t, f"değişmemiş ifade: {kalan}"
    return t + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--marka", required=True, choices=["bd", "zen", "dd"])
    ap.add_argument("--zemin", default="ref", choices=["ref", "beyaz"])
    ap.add_argument("--grup", required=True, choices=list(ACI))
    ap.add_argument("--not", dest="notu")
    ap.add_argument("--cikti")
    a = ap.parse_args()
    if (a.marka, a.zemin) not in KAYNAK:
        sys.exit("beyaz zemin istemi yalnız DD B için var")
    t = kur(a.marka, a.zemin, a.grup, a.notu)
    if a.cikti:
        Path(a.cikti).write_text(t, encoding="utf-8")
        print(a.cikti, len(t))
    else:
        print(t)


if __name__ == "__main__":
    main()
