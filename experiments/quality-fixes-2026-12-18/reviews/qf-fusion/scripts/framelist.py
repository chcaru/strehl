"""qf-review-fusion: list a capture's frames by role from a render's four-shot record (read only).

    python -I framelist.py <capture dir> <groups.json> <out.txt> [base-planes lo hi]

Base frames: member 1 of each group and the three after it. Every other frame is written (highlight groups and
retakes; the RAW test later sorts them by level). With `base-planes lo hi`, base frames of planes lo..hi are
added too.
"""
import json
import pathlib
import re
import sys

cap, rec, out = pathlib.Path(sys.argv[1]), sys.argv[2], sys.argv[3]
lo, hi = (int(sys.argv[5]), int(sys.argv[6])) if len(sys.argv) > 6 else (None, None)
num = lambda s: int(re.search(r'frame-(\d+)', s).group(1))  # noqa: E731
base = {}
for g in json.load(open(rec, encoding='utf-8'))['groups']:
    m1 = num(g['member1'])
    for k in range(4):
        base[m1 + k] = g['plane']
frames = sorted(cap.glob('frame-*.ARW.straw'), key=lambda p: num(p.name))
keep = [p for p in frames if num(p.name) not in base or (lo is not None and lo <= base[num(p.name)] <= hi)]
pathlib.Path(out).write_text('\n'.join(str(p) for p in keep) + '\n', encoding='utf-8')
print(out, 'frames', len(frames), 'base', len(base), 'written', len(keep))
