#!/bin/sh
# Fetch the pilot's inputs from the Internet Archive into data/ (which git ignores).
#
#   sh fetch.sh                 # the 31 sample pages and the item's OCR files
#   USER_AGENT="name/version" sh fetch.sh
#
# The Archive asks automated clients to send a descriptive User-Agent, to pause
# between requests and to honour 429 responses:
# https://archive.org/developers/bots.html
set -eu

ID="summacontragenti01thomuoft"
UA="${USER_AGENT:-book-ocr-research/0.1}"
HERE="$(cd "$(dirname "$0")" && pwd)"
DATA="$HERE/data"
LEAVES="3 5 8 9 10 11 12 13 14 15 16 17 18 19 20 32 37 60 61 100 101 120 136 140 141 144 182 209 211 214 229"

mkdir -p "$DATA/img"

get() {  # get <url> <file>: skip files already present, wait a second after each download
  if [ ! -s "$2" ]; then
    curl -sSL --fail --retry 3 --retry-delay 5 -A "$UA" -o "$2" "$1"
    sleep 1
  fi
}

# Word boxes and confidences (hOCR), per-character detail (ABBYY XML), printed page numbers, item metadata.
for suffix in _hocr.html _abbyy.gz _page_numbers.json _meta.xml; do
  get "https://archive.org/download/$ID/$ID$suffix" "$DATA/scg$suffix"
done

# Single page images, without downloading the 141 MB image archive. Leaf N is served as page/nN.jpg.
for n in $LEAVES; do
  get "https://archive.org/download/$ID/page/n$n.jpg" "$DATA/img/$(printf 'leaf%04d.jpg' "$n")"
done

echo "Fetched into $DATA"
