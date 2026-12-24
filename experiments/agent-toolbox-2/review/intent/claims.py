"""Independent claims of a patent, from a saved public page (patents.google.com).

usage: python -I claims.py <folder of saved .html pages>
A claim counts as independent when it names no other claim. The pages are fetched apart from this
script, with no detail of anyone in the request:  curl -sSL -o US123.html <public address>
"""
import html
import pathlib
import re
import sys


def text(fragment):
    fragment = re.sub(r"<[^>]+>", " ", fragment)
    return re.sub(r"\s+", " ", html.unescape(fragment)).strip()


def field(page, prop):
    found = re.search(r'itemprop="%s"[^>]*>(.*?)<' % prop, page, re.S)
    return text(found.group(1)) if found else "?"


for path in sorted(pathlib.Path(sys.argv[1]).glob("*.html")):
    page = path.read_text(encoding="utf-8", errors="replace")
    start = page.find('itemprop="claims"')
    print("=" * 100)
    print(path.stem, "|", field(page, "title"))
    print("  owner now:", field(page, "assigneeCurrent"), "| status:", field(page, "ifiStatus"),
          "| priority:", field(page, "priorityDate"), "| expiry:", field(page, "expiration"))
    if start < 0:
        print("  NO CLAIMS ON THE PAGE")
        continue
    end = page.find("</section>", start)
    claims = page[start:end]
    parts = re.split(r'<div[^>]*\bnum="0*(\d+)"[^>]*class="claim"[^>]*>|'
                     r'<div[^>]*class="claim"[^>]*\bnum="0*(\d+)"[^>]*>', claims)
    seen = set()
    for at in range(1, len(parts) - 2, 3):
        number = parts[at] or parts[at + 1]
        words = text(parts[at + 2])
        if number in seen:
            continue
        seen.add(number)
        if not re.search(r"\b(of|to|in|with|by) (any (one )?of )?claims? \d", words):
            print("  [%s] %s" % (number, words))
    print("  claims in all:", len(seen))
