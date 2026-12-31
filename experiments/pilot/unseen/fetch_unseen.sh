#!/bin/sh
# Fetch the third set: eight pages from two books that are unlikely to be in any model's training data.
# Both are Wellcome Library scans with a Public Domain Mark, added to the Internet Archive in December 2026.
#
#   u1-u4  Samuel William Langston Parker, "On the effects of certain mental and bodily states upon the
#          imagination", Birmingham, printed by Josiah Allen, 1876. Item b20405169, leaves 30, 70, 110, 150.
#   u5-u8  Dale Ingram, "An essay on the cause and seat of the gout", Reading, J. Newbery and C. Micklewright,
#          1743. Item b3054726x_0001, leaves 20, 40, 60, 80. Long s, italics, catchwords, signature marks.
set -eu
UA="${USER_AGENT:-book-ocr-research/0.1}"
DATA="$(cd "$(dirname "$0")/.." && pwd)/data/unseen"
mkdir -p "$DATA/img"
get() {  # get <item> <leaf> <name>
  f="$DATA/img/$(printf '%s%04d.jpg' "$3" "$2")"
  if [ ! -s "$f" ]; then
    curl -sSL --fail --retry 3 --retry-delay 5 -A "$UA" -o "$f" "https://archive.org/download/$1/page/n$2.jpg"
    sleep 1
  fi
}
for n in 30 70 110 150; do get b20405169 "$n" parker; done
for n in 20 40 60 80; do get b3054726x_0001 "$n" ingram; done
echo "Fetched into $DATA"
