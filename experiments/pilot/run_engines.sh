#!/bin/sh
# Produce the four readings of the sample pages. Run fetch.sh first.
#
#   1. ABBYY FineReader (2008): already in the Archive's hOCR file; parsed here.
#   2. Apple Vision: macOS only; needs the Swift compiler.
#   3. Marker `fast` mode (Indra): needs marker-pdf 2.2 on PATH.
#   4. Marker `vllm` mode (Surya OCR 2.5): needs marker-pdf 2.2 and llama.cpp's llama-server.
#
# Marker downloads its model weights on first use. Their licence is not a
# permissive one; read docs/RESEARCH.md before using these outputs outside tests.
set -eu

HERE="$(cd "$(dirname "$0")" && pwd)"
DATA="$HERE/data"
PY="${PYTHON:-python3}"
cd "$DATA"

# 1. ABBYY text with word boxes, from the Archive's hOCR
"$PY" "$HERE/hocr.py" scg_hocr.html scg_pages.json

# 2. Apple Vision, language correction off (0) and on (1)
swiftc -O "$HERE/vision_ocr.swift" -o vision_ocr
./vision_ocr 0 img/leaf*.jpg > vision_nocorr.json
./vision_ocr 1 img/leaf*.jpg > vision_corr.json

# 3 and 4. Marker, one page at a time so a failure on one page does not hide the rest
for f in img/leaf*.jpg; do
  b="$(basename "$f" .jpg)"
  [ -s "marker_fast/$b/$b.json" ] || marker_single "$f" --force_ocr --mode fast \
      --output_format json --output_dir marker_fast --disable_tqdm > "marker_fast_$b.log" 2>&1
  [ -s "marker_vlm/$b/$b.json" ] || marker_single "$f" --force_ocr --mode vllm --keep_server \
      --output_format json --output_dir marker_vlm --disable_tqdm > "marker_vlm_$b.log" 2>&1
done

echo "Readings are in $DATA. --keep_server leaves a llama-server process running; stop it when done."
