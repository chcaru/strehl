"""Lane frame-blur: the smear detector, and the reviewer's measure as the reference, from fb_measure.py's rows.

  python fb_detect.py <rows.jsonl.gz> [...] --out <members.jsonl>

The detector (fixed before any vibrating stack was read; the record states it):

- A group is the members of one exposure group (same plane, same group id). The single-shot settle series have no
  groups; there four consecutive frames of one series form a pseudo-group (same position, same focus, 20 s apart).
- Per tile and member, P[m, t, k]: power in band H (0.15-0.45 cycles per plane pixel, one green parity) over the
  tile's mean squared, in four orientation sectors k (detail along x, 45 deg, along y, 135 deg). `F` variant: the
  full-resolution green, 0.15-0.35 cycles/px, 512 px tiles.
- Witness tiles: no member has a clipped site in the tile; the group's median member power summed over sectors is at
  least WIT_FLOOR times the group's 20th percentile tile; the WIT_N strongest such tiles. Fewer than WIT_MIN: no
  verdict ("no witness").
- q[m, k] = median over witness tiles of P[m, t, k] / max_j P[j, t, k]: each member against the group's sharpest, per
  direction. Score s[m] = sqrt(min_k q[m, k]) (amplitude); axis = the k of the minimum; anisotropy
  sqrt(min_k q / max_k q).
- A member is flagged when s < TAU.

The reviewer's measure (`member_blur.py`, restated here so its values can be compared member by member; its
per-stack shares are reproduced in the log as a check): full-resolution ring 2 (0.15-0.25 cycles/px) on the tiles
whose best plane (by member 1's ring 2) is within one plane of the group's, each member over the group's sharpest,
median over tiles, square root.
"""
import collections
import gzip
import json
import sys

import numpy as np

WIT_N = 16
WIT_MIN = 4
WIT_FLOOR = 4.0
CLIP = 0.0


def load(paths):
    rows = []
    for p in paths:
        with gzip.open(p, 'rt') as f:
            rows += [json.loads(l) for l in f]
    return rows


def groups_of(rows):
    """(tag, stack, ordinal, group) -> members sorted by member index; single-shot series as pseudo-groups."""
    g = collections.OrderedDict()
    single = collections.defaultdict(list)
    for r in rows:
        if r['tag'] in ('a1', 'a2'):
            single[r['tag']].append(r)
            continue
        g.setdefault((r['tag'], r['stack'], r['ordinal'], r['group']), []).append(r)
    for tag, rs in single.items():
        rs.sort(key=lambda r: r['t_ms'])
        for i in range(0, len(rs) - 3, 4):
            mem = [dict(r, member=k + 1) for k, r in enumerate(rs[i:i + 4])]
            g[(tag, 'series', i // 4, 'pseudo-%d' % (i // 4))] = mem
    for k in g:
        g[k].sort(key=lambda r: r['member'])
    return g


def detector(mem, key='sec', witness_by_first=False):
    """`witness_by_first`: the cheap variant for the capture side, witness tiles ranked by member 1's power alone (one
    pass over member 1, then only the witness tiles of the other members)."""
    P = np.array([m[key] for m in mem], float)          # members x tiles x 4
    if P.ndim != 3:
        return None                                       # half-resolution rows carry no `secf`
    # the 512 px full-resolution tiles sit on the same grid as the 256 px half-resolution ones (twice the coordinates)
    clip = np.array([m['clip'] for m in mem], float).max(0)
    G = P[0].sum(1) if witness_by_first else np.median(P.sum(2), axis=0)
    floor = np.percentile(G, 20)
    ok = (clip <= CLIP) & (G >= WIT_FLOOR * floor)
    idx = np.where(ok)[0]
    idx = idx[np.argsort(-G[idx])][:WIT_N]
    if len(idx) < WIT_MIN:
        return None
    R = P[:, idx, :] / np.maximum(P[:, idx, :].max(0, keepdims=True), 1e-30)
    q = np.median(R, axis=1)                              # members x 4
    s = np.sqrt(q.min(1))
    ax = q.argmin(1)
    an = np.sqrt(q.min(1) / q.max(1))
    return dict(s=s.tolist(), axis=ax.tolist(), aniso=an.tolist(), q=q.tolist(), tiles=len(idx),
                strength=float(np.median(G[idx]) / floor))


def reviewer_best(rows):
    """Per stack, each tile's best ordinal by member 1's full-resolution ring 2 (member_blur.py's rule)."""
    best = {}
    st = collections.defaultdict(dict)
    for r in rows:
        if r['member'] == 1 and r['tag'] not in ('a1', 'a2'):
            st[(r['tag'], r['stack'])][r['ordinal']] = r
    for k, first in st.items():
        ords = sorted(first)
        if not all(first[o]['fine'] for o in ords):
            continue                                      # half-resolution rows (FB_HALF): no full-resolution rings
        F = np.array([first[o]['fine'] for o in ords])[:, :, 1]
        best[k] = (np.array(ords), F.argmax(0))
    return best


def reviewer(mem, best):
    k = (mem[0]['tag'], mem[0]['stack'])
    if k not in best:
        return None
    ords, b = best[k]
    o = mem[0]['ordinal']
    tiles = np.where(np.abs(ords[b] - o) <= 1)[0]
    if len(tiles) < 3:
        return None
    p = np.array([[m['fine'][i][1] for i in tiles] for m in mem])
    return np.sqrt(np.median(p / p.max(0), axis=1)).tolist()


def tiers(spec_files):
    """frame name -> exposure tier, per capture folder, from the folder's events (frames.frame_map omits it)."""
    import pathlib
    out = {}
    for sf in spec_files:
        for line in pathlib.Path(sf).read_text().splitlines():
            if not line.strip():
                continue
            folder = pathlib.Path(line.split('\t', 1)[1])
            for l in open(folder / 'events.jsonl', encoding='utf-8'):
                e = json.loads(l)
                if e['event'] != 'capture_buffered':
                    continue
                for f in e['data']['response'].get('files') or []:
                    out[(folder.name, f['name'] + '.straw')] = f.get('tier') or e['data'].get('tier') or 'base'
    return out


def main():
    args = sys.argv[1:]
    out = args[args.index('--out') + 1]
    specs = args[args.index('--specs') + 1:] if '--specs' in args else []
    paths = [a for a in args[:args.index('--out')]]
    rows = load(paths)
    tier = tiers(specs)
    for r in rows:
        r['tier'] = tier.get((r['stack'], r['frame']), 'base')
    # highlight groups are not used for the reviewer's best-plane map
    rows_base = [r for r in rows if r['tier'] == 'base']
    best = reviewer_best(rows_base)
    with open(out, 'w') as f:
        for key, mem in groups_of(rows).items():
            if len(mem) < 2:
                continue
            d = detector(mem, 'sec')
            df = detector(mem, 'secf')
            d1 = detector(mem, 'sec', witness_by_first=True)
            rv = reviewer(mem, best) if key[0] not in ('a1', 'a2') and mem[0]['tier'] == 'base' else None
            for i, m in enumerate(mem):
                f.write(json.dumps(dict(
                    tag=key[0], stack=key[1], ordinal=key[2], group=key[3], member=m['member'], frame=m['frame'],
                    t_ms=m['t_ms'], member_s=m.get('member_s'), focus=m.get('focus'), level=m['level'],
                    s=None if d is None else d['s'][i], axis=None if d is None else d['axis'][i],
                    aniso=None if d is None else d['aniso'][i], q=None if d is None else d['q'][i],
                    tiles=None if d is None else d['tiles'], strength=None if d is None else d['strength'],
                    sF=None if df is None else df['s'][i], axisF=None if df is None else df['axis'][i],
                    s1=None if d1 is None else d1['s'][i], tier=m['tier'],
                    rev=None if rv is None else rv[i], n=len(mem))) + '\n')
    print('written', out)


if __name__ == '__main__':
    main()
