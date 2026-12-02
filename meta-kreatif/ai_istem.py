#!/usr/bin/env python3
"""AI sahneli şablon için Higgsfield üretim isteğini hazırlar (istem + parametreler + referans sırası).

  python ai_istem.py --sablon brands/blue-diamond/sablon_ekim26_yuzuk.json --tarif "polished white gold ..." \
      --referans <media_id_on> --referans <media_id_yan>

Çıktı JSON doğrudan generate_image params'ıdır (model, prompt, medias, quality, resolution, aspect_ratio, ...).
Önce get_cost ile maliyet bildirilir; Sahip onaylamadan üretim başlatılmaz."""
import argparse
import json
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sablon", required=True)
    ap.add_argument("--tarif", required=True, help="İngilizce ürün tarifi (packshot'tan)")
    ap.add_argument("--referans", action="append", default=[], help="Higgsfield media_id (ürün packshot'ları)")
    ap.add_argument("--stil-yok", action="store_true", help="stil referansını ekleme")
    a = ap.parse_args()
    T = json.loads(Path(a.sablon).read_text(encoding="utf-8"))
    A = T["uretim"]["ai"]
    medias = [{"value": m, "role": "image_references"} for m in a.referans]
    if not a.stil_yok and A.get("stil_referansi"):
        st = A["stil_referansi"]  # önceki üretimin job_id'si (BD) veya yüklenen görselin media_id'si (Zen/DD)
        medias.append({"value": st.get("job_id") or st["media_id"], "role": "image_references"})
    tarif = a.tarif.strip().rstrip(".") + "."
    out = {"model": A["model"], **A["params"], "medias": medias, "prompt": A["istem"].replace("{urun_tarifi}", tarif)}
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
