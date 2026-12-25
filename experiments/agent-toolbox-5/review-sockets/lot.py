"""lot.py <counted.txt> <seed> [show]: ten of the author's counted changes by lot.

Without `show` only the lane and the words of the change are printed, in mixed
order, never the author's route. An item is what stands between two semicolons.
An item counted several times (x5) is in the lot that many times.
"""
import random
import re
import sys
from pathlib import Path

lines = Path(sys.argv[1]).read_text(encoding="utf-8").splitlines()
items, lane, route, held = [], None, None, ""


def close():
    global held
    for part in re.split(r";\s+", held):
        part = re.sub(r"\s{5,}\d+.*$", "", part.strip()).strip()
        if part and route:
            times = re.findall(r"\bx(\d+)", part)
            items.extend([(lane, route, part)] * (int(times[0]) if times else 1))
    held = ""


for line in lines[6:]:
    head = re.match(r"  (\S+)\s{2,}(.*)", line)
    if head and not line.startswith("     "):
        close()
        route, held = head[1], head[2]
    elif line.startswith("     "):
        held += "  " + line.strip()
    else:
        close()
        if line.strip():
            lane, route = line.split(" (")[0], None
close()
draw = random.Random(int(sys.argv[2])).sample(items, 10)
print(len(items), "items in the lot")
for k, (lane, route, part) in enumerate(draw, 1):
    print(f"{k:2} {lane}: {part}" + (f"   ==> {route}" if len(sys.argv) > 3 else ""))
