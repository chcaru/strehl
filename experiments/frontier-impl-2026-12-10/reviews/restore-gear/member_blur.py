"""Review of lane restore-gear, beetle pass: when frames go soft. Per group (in capture order, retakes included),
each member's full-resolution green ring 2 (0.15-0.25 cycles/px) power on the tiles in focus at that plane (within
one plane of the tile's best, from n1's... each stack's own best plane by ring 2), over the group's sharpest
member: 1.00 for the sharpest; a member blurred during its own exposure reads less. Printed with the time since the
hold settled, and summarised per stack: the share of frames under 0.90, under 0.80, by member index, and by thirds
of the stack's time.

  python member_blur.py <frames2.jsonl> <caps folder>
"""
import collections
import json
import pathlib
import sys

import numpy as np

NAMES = {'stack-1797077710177-12054': 'n1', 'stack-1797078314399-12054': 'n2',
         'stack-1797078967033-12054': 'n3', 'stack-1797079348439-12054': 'n4'}


def settled(folder):
    for l in (folder / 'events.jsonl').read_text().splitlines():
        e = json.loads(l)
        if e['event'] == 'holds_settled':
            return e['unix_ms']


def main():
    rows = [json.loads(l) for l in open(sys.argv[1])]
    caps = pathlib.Path(sys.argv[2])
    st = collections.defaultdict(list)
    for r in rows:
        st[r['stack']].append(r)
    for s, rs in st.items():
        n = NAMES[s]
        t0 = settled(caps / s)
        first = {}
        for r in rs:
            if r['member'] == 1:
                first[r['ordinal']] = r
        F = np.array([first[k]['fine'] for k in sorted(first)])[:, :, 1]
        best = F.argmax(0)
        groups = collections.OrderedDict()
        for r in rs:
            groups.setdefault((r['ordinal'], r['group']), []).append(r)
        vals = []
        print('== %s (ordinal, seconds after settle: members over the group\'s sharpest, ring 2)' % n)
        line = []
        for (o, g), mem in groups.items():
            tiles = np.where(np.abs(best - o) <= 1)[0]
            if len(tiles) < 3:
                continue
            p = np.array([[m['fine'][i][1] for i in tiles] for m in sorted(mem, key=lambda m: m['member'])])
            rel = np.sqrt(np.median(p / p.max(0), axis=1))
            t = (mem[0]['t_ms'] - t0) / 1000
            for k, v in enumerate(rel):
                vals.append((k + 1, t, v))
            line.append('%d@%.0f:%s' % (o, t, '/'.join('%.2f' % v for v in rel)))
        for i in range(0, len(line), 6):
            print('   ' + '  '.join(line[i:i + 6]))
        v = np.array(vals)
        tmax = v[:, 1].max()
        print('   frames: %d; under 0.90: %.2f; under 0.80: %.2f; by member (median): %s; by thirds of time '
              '(share under 0.90): %s' % (
                  len(v), float((v[:, 2] < 0.9).mean()), float((v[:, 2] < 0.8).mean()),
                  ' '.join('%.2f' % np.median(v[v[:, 0] == m, 2]) for m in (1, 2, 3, 4)),
                  ' '.join('%.2f' % float((v[(v[:, 1] >= a * tmax / 3) & (v[:, 1] <= (a + 1) * tmax / 3), 2] < 0.9)
                                          .mean()) for a in range(3))))


if __name__ == '__main__':
    main()
