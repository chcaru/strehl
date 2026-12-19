"""Review qf-restack: summarise qfr-rawdump lines for one region over a capture's frames.

    python -I rawsum.py <dump.jsonl> <groups.json> [top]

Base frames are the four members of each plane's base group (from the render's four-shot record: member 1
and the three frames after it); every other frame whose G1 never reaches 15000 above black is taken as a highlight (companion) frame, the
rest as retakes. For base and
companion frames apart: the count of frames with any pinned photosite per CFA colour, the largest pinned count,
and the frames whose region is sharpest (companions by their G1 focus figure, which no pin flattens).
"""
import json
import re
import sys

rows = [json.loads(line) for line in open(sys.argv[1], encoding='utf-8')]
top = int(sys.argv[3]) if len(sys.argv) > 3 else 8
groups = json.load(open(sys.argv[2], encoding='utf-8'))['groups']
num = lambda name: int(re.search(r'(\d+)', name).group(1))  # noqa: E731
base = {}
for g in groups:
    m1 = num(g['member1'].split('\\')[-1])
    for k in range(4):
        base[m1 + k] = g['plane']
comp, bas, other = [], [], []
for r in rows:
    n = num(r['frame'])
    r['n'] = n
    r['plane'] = base.get(n)
    if n in base:
        bas.append(r)
    elif r['max_above_black']['G1'] < 15000:
        comp.append(r)
    else:
        other.append(r)


def summary(name, rs):
    print('%s frames: %d' % (name, len(rs)))
    for c in ('R', 'G1', 'G2', 'B'):
        pinned = [r['pinned'][c] for r in rs]
        print('  %-2s frames with a pinned photosite %d, largest count %d, median max above black %.0f' % (
            c, sum(1 for p in pinned if p), max(pinned), sorted(r['max_above_black'][c] for r in rs)[len(rs) // 2]))


summary('base', bas)
summary('companion (no G1 photosite near the pin)', comp)
print('other frames (retakes and pinned frames outside the record): %d' % len(other))
print('sharpest companion frames (G1 focus):')
for r in sorted(comp, key=lambda r: -r['focus_g1'])[:top]:
    print('  %s focus %.0f max R %.0f G1 %.0f G2 %.0f B %.0f pinned %s' % (
        r['frame'], r['focus_g1'], r['max_above_black']['R'], r['max_above_black']['G1'],
        r['max_above_black']['G2'], r['max_above_black']['B'], r['pinned']))
print('base frames with the most pinned G1 photosites:')
for r in sorted(bas, key=lambda r: -r['pinned']['G1'])[:top]:
    print('  %s plane %s pinned %s' % (r['frame'], r['plane'], r['pinned']))
