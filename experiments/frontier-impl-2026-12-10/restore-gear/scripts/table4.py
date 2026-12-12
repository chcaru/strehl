"""Lane restore-gear, round 4: the item 5 tables from measure4.py's outputs (results/round4/).

  python table4.py > results/round4/tables.txt
"""
import json
import pathlib

R4 = pathlib.Path(__file__).resolve().parents[1] / 'results' / 'round4'


def load(name):
    p = R4 / name
    return json.loads(p.read_text()) if p.exists() else None


def ring(d, tag):
    r = d['ring'].get(tag)
    return '%.1f %%' % (100 * r['darkened_half']) if r else '-'


def same(s, tag, cls, k):
    v = s.get(tag, {}).get(cls)
    return '%.3f' % v[k][0] if v else '-'


print('Switch 2 alone (today path): ring = R3 reading 2 (annulus 3-8 px outside glint cores darkened below half the')
print('unrestored); amplitude over today per ring 1-4 on textured / smooth / ground tiles; ground mean and banding.')
print('| Stack | Ring today | Ring switch 2 | Textured rings 1-4 | Smooth ring 3 | Ground ring 3 | Ground mean, banding (off / switch 2) |')
print('| --- | --- | --- | --- | --- | --- | --- |')
for st in ('prod', 'bf', 'sc', 'ld', 'b1', 'g', 'b5', 'b6'):
    d = load('single-%s.json' % st)
    s = load('single-%s-same.json' % st)
    gr = load('single-%s-ground.json' % st)
    if not d:
        continue
    a, a2 = d['today'], [t for t in d['ring'] if t != d['today']][0]
    tex = ' / '.join(same(s, a2, 'textured', k) for k in range(4))
    g0, g2 = gr[d['off']], gr[a2]
    print('| %s | %s | %s | %s | %s | %s | %.6f, %.6f / %.6f, %.6f |' % (
        st, ring(d, a), ring(d, a2), tex, same(s, a2, 'smooth', 2), same(s, a2, 'ground', 2),
        g0['mean'], g0['row_banding'], g2['mean'], g2['row_banding']))
print()
print('Switches 1 and 2 (with the check) under windows-first, against round 5 (unrestored, same capture):')
print('| Stack | Ring round 5 -> switches 1+2 | Textured rings 1-4 over today* | Ground mean, banding (round 5 / 1+2) |')
print('| --- | --- | --- | --- |')
for st in ('b5', 'b6', 'b7', 'b2', 'g'):
    d = load('single-%s-wf.json' % st)
    s = load('single-%s-wf-same.json' % st)
    gr = load('single-%s-wf-ground.json' % st)
    if not d:
        continue
    arm = [t for t in d['ring'] if t != d['today']][0]
    tex = ' / '.join(same(s, arm, 'textured', k) for k in range(4))
    g0, g2 = gr[d['off']], gr[arm]
    print('| %s | %s | %s | %.6f, %.6f / %.6f, %.6f |' % (
        st, ring(d, arm), tex, g0['mean'], g0['row_banding'], g2['mean'], g2['row_banding']))
print('* over the `today` render named in each single-*-wf.json (B5, B6: today\'s default; B7, B2, g: round 5).')
print()
p = load('pair-b5b6.json')
if p:
    print('B5 and B6 as an arm pair, textured tiles, over round 5 (unrestored windows-first), and a blind mask matched')
    print('in ring-3 noise power:')
    print('| Arm | k | Detail rings 1-4 | Noise rings 1-4 | Detail over the matched mask, rings 1-4 |')
    print('| --- | --- | --- | --- | --- |')
    for a, v in p['arms'].items():
        rs = v['rings']
        print('| %s | %.3f | %s | %s | %s |' % (
            a, v['k'], ' / '.join('%.3f' % r['detail'] for r in rs), ' / '.join('%.3f' % r['noise'] for r in rs),
            ' / '.join('%.3f' % r['over_usm'] for r in rs)))
