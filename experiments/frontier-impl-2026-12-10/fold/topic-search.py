import re, sys
p = sys.argv[1]
lines = open(p, encoding="utf-8").read().split("\n")
s4 = next(i for i, l in enumerate(lines) if l.startswith("## 4. "))
e4 = next(i for i, l in enumerate(lines) if l.startswith("## 5. "))
kws = sys.argv[2:]
for kw in kws:
    rx = re.compile(kw, re.I)
    hits = []
    for i in range(s4, e4):
        m = re.match(r"^\| (\d+) \|", lines[i])
        if m and rx.search(lines[i]):
            hits.append(m.group(1))
    print("%-28s %d rows: %s" % (kw, len(hits), " ".join(hits[:40])))
