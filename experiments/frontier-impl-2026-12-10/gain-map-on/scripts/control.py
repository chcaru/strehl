"""Lane gain-map-on: the control for `lane.same_but_dates`. A copy of an export with one byte changed outside every
date string must fail; a copy with one date digit changed must pass; the file against itself must pass.

usage: python -I control.py FILE
"""
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lane as L  # noqa: E402

src = Path(sys.argv[1])
work = L.SCRATCH / "work" / "control"
work.mkdir(parents=True, exist_ok=True)
data = bytearray(src.read_bytes())
dates = [(m.start(), m.end()) for m in L.DATE.finditer(bytes(data))]
outside = len(data) // 2
while any(s <= outside < e for s, e in dates):
    outside += 1
cases = []
one = bytearray(data)
one[outside] ^= 1
cases.append(("one byte flipped outside the dates", bytes(one), False))
if dates:
    dated = bytearray(data)
    s, _ = dates[0]
    dated[s + 3] = ord("0") if dated[s + 3] != ord("0") else ord("1")
    cases.append(("one date digit changed", bytes(dated), True))
cases.append(("the file itself", bytes(data), True))
ok = True
for label, content, want in cases:
    copy = work / "copy.bin"
    copy.write_bytes(content)
    got, detail = L.same_but_dates(src, copy)
    ok &= got == want
    print(f"{label}: same but the date {got} (want {want}); {detail}")
    copy.unlink()
shutil.rmtree(work)
print(f"CONTROL PASS: {ok}")
