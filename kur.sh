#!/usr/bin/env bash
# Hero Generator kit kurulumu: depo klasöründen /home/claude altına bağlar, kütüphaneleri kurar.
set -e
KOK="$(cd "$(dirname "$0")" && pwd)"
for d in meta-kreatif; do
  if [ "$KOK/$d" != "/home/claude/$d" ]; then rm -rf "/home/claude/$d"; ln -s "$KOK/$d" "/home/claude/$d"; fi
done
pip install --break-system-packages -q 'rembg[cpu]' scipy opencv-python-headless
python3 -c "import rembg, scipy, cv2" && echo "kit hazır: /home/claude/meta-kreatif"
