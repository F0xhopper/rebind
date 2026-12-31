#!/bin/sh
# Fetch the six harder pages into ../data/hard/ (which git ignores).
#   h1-h4: Burke, "A philosophical enquiry ...", London 1757 (long s, catchwords, a symbol footnote)
#   h5-h6: Thomas Aquinas, Opera omnia (Leonine edition) vol. 4, Rome 1882-1888 (Latin, two columns, margin notes)
# Same manners as ../fetch.sh: descriptive User-Agent, a pause between requests.
set -eu
UA="${USER_AGENT:-book-ocr-research/0.1}"
HERE="$(cd "$(dirname "$0")" && pwd)"
DATA="$HERE/../data/hard"
mkdir -p "$DATA/img"
get() { if [ ! -s "$2" ]; then curl -sSL --fail --retry 3 --retry-delay 5 -A "$UA" -o "$2" "$1"; sleep 1; fi; }
B=enqphilosophical00burkrich
for n in 30 60 100 150; do get "https://archive.org/download/$B/page/n$n.jpg" "$DATA/img/$(printf 'burke%04d.jpg' "$n")"; done
get "https://archive.org/download/$B/${B}_hocr.html" "$DATA/burke_hocr.html"   # the Archive's own Tesseract 5.3.0 text
L=operaomniaiussui04thom
for n in 120 260; do get "https://archive.org/download/$L/page/n$n.jpg" "$DATA/img/$(printf 'leon%04d.jpg' "$n")"; done
echo "Fetched into $DATA"
