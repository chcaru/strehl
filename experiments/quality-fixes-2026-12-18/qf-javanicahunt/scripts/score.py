"""Second pass: which plants were written down before the key was opened (a note within 15 px)."""
import json, re, sys
key = json.load(open(sys.argv[1]))
notes = open(sys.argv[2], encoding="utf8").read().splitlines()
pts = []
for n in notes:
    for a, b in re.findall(r"\((\d+),(\d+)\)", n):
        pts.append((int(a), int(b), n[:7]))
got = {}
for k, x, y in key:
    hit = [p for p in pts if abs(p[0] - x) <= 15 and abs(p[1] - y) <= 15]
    got.setdefault(k, [0, 0]); got[k][1] += 1; got[k][0] += bool(hit)
    print(k, x, y, "written down" if hit else "MISSED", hit[:1])
print(got)
