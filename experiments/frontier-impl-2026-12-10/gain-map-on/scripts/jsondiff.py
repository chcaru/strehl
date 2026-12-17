"""Lane gain-map-on: the paths at which two JSON files differ, with both values (shortened).

usage: python -I jsondiff.py A.json B.json
"""
import json
import sys


def walk(a, b, path, out):
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            walk(a.get(k, "<absent>"), b.get(k, "<absent>"), f"{path}.{k}", out)
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for i, (x, y) in enumerate(zip(a, b)):
            walk(x, y, f"{path}[{i}]", out)
    elif a != b:
        out.append(f"{path}: {json.dumps(a)[:160]} -> {json.dumps(b)[:160]}")


out = []
a, b = (json.load(open(p, encoding="utf-8")) for p in sys.argv[1:3])
walk(a, b, "", out)
print("\n".join(out) if out else "equal")
