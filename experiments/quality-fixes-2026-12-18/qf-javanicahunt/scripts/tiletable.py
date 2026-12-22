"""One row for each of the 384 tiles, from the sheets of both passes and the notes.

    python tiletable.py <tiles.json> <second-pass.txt> <second-key.json> <out csv> <first-pass.txt> <folder of the x64 ground sheets>
A note goes to every tile its coordinates touch. A note on a planted control is marked as such.
"""
import csv
import json
import pathlib
import re
import sys

tiles, notes, key = json.load(open(sys.argv[1])), open(sys.argv[2], encoding='utf8').read().splitlines(), json.load(open(sys.argv[3]))
P = re.compile(r'\((\d+)(?:\.\.(\d+))?,(\d+)(?:\.\.(\d+))?\)')
notes += open(sys.argv[5], encoding='utf8').read().splitlines()
x64 = {tuple(int(v) for v in re.findall(r'\d+', p.stem)) for p in pathlib.Path(sys.argv[6]).glob('g_r*.png')}
seen, at = set(), {}
for n in notes:
    m = re.match(r'r(\d+) c(\d+) \| ', n)
    if m:
        seen |= {(int(m[1]) + i, int(m[2]) + j) for i in (0, 1) for j in (0, 1)}
    for part in n.split('| ', 1)[1].split(';'):
        for x0, x1, y0, y1 in P.findall(part):
            x0, y0 = int(x0), int(y0)
            x1, y1 = int(x1 or x0), int(y1 or y0)
            plant = any(abs(x0 - k[1]) <= 15 and abs(y0 - k[2]) <= 15 and x0 == x1 for k in key)
            t = 'planted control' if plant else re.sub(r'( ,)+', ',', re.sub(r'\s+', ' ', P.sub('', part))).strip(' ,')
            for i in range(y0 // 400, y1 // 400 + 1):
                for j in range(x0 // 400, x1 // 400 + 1):
                    if t not in at.setdefault((i, j), []):
                        at[i, j].append(t)
rows = 0
with open(sys.argv[4], 'w', newline='', encoding='utf8') as f:
    w = csv.writer(f)
    w.writerow(['tile_row', 'tile_col', 'x', 'y', 'black_share', 'median_nits', 'first_pass', 'second_pass', 'seen'])
    for t in tiles:
        k = (t['r'], t['c'])
        two = k in seen
        if t['x'] >= 9504 or t['y'] >= 6336:
            continue
        s = '; '.join(at.get(k, [])) or 'nothing obvious'
        w.writerow([*k, t['x'], t['y'], '%.2f' % t['black'], '%.2f' % t['median'], 'native, light x1 and x8' + (', ground x64' if (t['r'] // 2 * 2, t['c'] // 2 * 2) in x64 else ''),
                    'native, light x3' if two else 'no', s])
        rows += 1
print(len(x64), 'x64 sheets;', rows, 'tiles,', len(seen), 'in the second pass,', sum(bool(at.get((t['r'], t['c']))) for t in tiles), 'with something written down')
