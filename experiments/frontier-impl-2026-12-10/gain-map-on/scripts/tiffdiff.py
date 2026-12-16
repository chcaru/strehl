"""Lane gain-map-on: where two TIFF exports differ, with the bytes around each difference.

usage: python -I tiffdiff.py A.tiff B.tiff
"""
import sys
from pathlib import Path

a, b = (Path(p).read_bytes() for p in sys.argv[1:3])
assert len(a) == len(b), (len(a), len(b))
diff = []
for start in range(0, len(a), 1 << 16):
    if a[start:start + (1 << 16)] != b[start:start + (1 << 16)]:
        diff += [i for i in range(start, min(len(a), start + (1 << 16))) if a[i] != b[i]]
print(f"{len(diff)} bytes differ of {len(a)}")
shown = -100
for i in diff:
    if i - shown < 40:
        continue
    shown = i
    lo, hi = max(0, i - 40), min(len(a), i + 40)
    print(f"offset {i}:")
    print("  A", a[lo:hi])
    print("  B", b[lo:hi])
