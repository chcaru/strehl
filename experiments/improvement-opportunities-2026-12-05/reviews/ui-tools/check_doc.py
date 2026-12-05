import re
import sys
from pathlib import Path

doc = Path(sys.argv[1])
shots = Path(sys.argv[2])
raw = doc.read_bytes()
text = raw.decode("utf-8")

bad = [(i + 1, ch) for i, line in enumerate(text.split("\n")) for ch in line if ord(ch) > 126 or (ord(ch) < 32 and ch != "\t")]
print("non-ascii or control chars:", len(bad), bad[:10])
print("ends with one newline:", raw.endswith(b"\n") and not raw.endswith(b"\n\n"))
print("has CR:", b"\r" in raw)
print("lines:", text.count("\n"), "words:", len(text.split()))

heads = [int(m) for m in re.findall(r"^\*\*X(\d+)\.", text, flags=re.M)]
rows = [int(m) for m in re.findall(r"^\| X(\d+) \|", text, flags=re.M)]
ids = sorted(heads + rows)
print("item ids:", len(ids), "first", ids[0], "last", ids[-1], "missing", sorted(set(range(1, ids[-1] + 1)) - set(ids)), "dupes", sorted({i for i in ids if ids.count(i) > 1}))

for line in text.split("\n"):
    if line.startswith("|"):
        cells = line.count("|") - line.count("\\|")
        if cells not in (7,):
            print("table row with", cells, "bars:", line[:70])

names = set(re.findall(r"`((?:0[1-5]|1[0-3])-[a-z0-9-]+?)(?:\.png)?`", text))
have = {p.stem for p in shots.glob("*.png")}
print("screenshot names cited:", len(names), "missing files:", sorted(names - have))
tail = text.split("Inspected one by one (48):", 1)[1].split("Rendered and not opened", 1)[0]
listed = re.findall(r"`([0-9a-z-]+)`", tail)
print("inspected listed:", len(listed), "unique", len(set(listed)), "not on disk", sorted(set(listed) - have))
print("total pngs:", len(have))
long_lines = [i + 1 for i, line in enumerate(text.split("\n")) if len(line) > 80 and not line.startswith("|")]
print("prose lines over 80 chars:", long_lines[:20])
