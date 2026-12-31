"""Parse an Internet Archive hOCR file into pages -> lines -> words with boxes, font size and confidence."""
import re, json, sys, html
from statistics import median

PAGE = re.compile(r'<div class="ocr_page" id="page_(\d+)" title="bbox (\d+) (\d+) (\d+) (\d+)[^"]*">(.*?)(?=<div class="ocr_page"|</body>)', re.S)
LINE = re.compile(r'<span class="ocr_line"[^>]*title="bbox (\d+) (\d+) (\d+) (\d+)[^"]*?(?:x_fsize (\d+))?[^"]*"[^>]*>(.*?)</span>\s*(?=<span class="ocr_line"|</p>)', re.S)
WORD = re.compile(r'<span class="ocrx_word"[^>]*title="bbox (\d+) (\d+) (\d+) (\d+); x_wconf (\d+)(?:; x_fsize (\d+))?[^"]*"[^>]*>(.*?)</span>', re.S)
TAG = re.compile(r'<[^>]+>')

def parse(path):
    h = open(path, encoding='utf-8').read()
    pages = []
    for m in PAGE.finditer(h):
        idx = int(m.group(1)); w, hgt = int(m.group(4)), int(m.group(5))
        lines = []
        for lm in LINE.finditer(m.group(6)):
            words = []
            for wm in WORD.finditer(lm.group(6)):
                t = html.unescape(TAG.sub('', wm.group(7))).strip()
                if t:
                    words.append({'b': [int(wm.group(i)) for i in range(1, 5)], 'c': int(wm.group(5)),
                                  'fs': int(wm.group(6)) if wm.group(6) else None, 't': t})
            if words:
                fs = [x['fs'] for x in words if x['fs']]
                lines.append({'b': [int(lm.group(i)) for i in range(1, 5)], 'fs': median(fs) if fs else None,
                              't': ' '.join(x['t'] for x in words), 'w': words})
        pages.append({'i': idx, 'w': w, 'h': hgt, 'lines': lines})
    return pages

if __name__ == '__main__':
    pages = parse(sys.argv[1])
    json.dump(pages, open(sys.argv[2], 'w'))
    print(len(pages), 'pages', sum(len(p['lines']) for p in pages), 'lines', sum(len(l['w']) for p in pages for l in p['lines']), 'words')
