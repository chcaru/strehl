"""Lane frame-blur, round 3: the whole-stack verdict against still frames of the same scene, and its controls.

  python r3_whole.py <rows-slim.jsonl.gz> <rows-r3a.jsonl.gz> <rows-r3lib.jsonl.gz> <lib-pairs.json> <out dir>

The measure, W, for a frame against a reference frame of the same scene at the nearest focus (no knowledge of the
direction): on the 16 tiles of the reviewer's 256 px grid that are strongest in the reference (band H, 0.15-0.45
cycles per lattice pixel, half-resolution green, at least 4 times the reference's 20th-percentile tile, no clipped
site in either frame), per orientation sector k (x, 45, y, 135) r_k = median over tiles of the frame's power over the
reference's; W = sqrt(min r / max r), the detail along the worst direction over that along the best, relative to the
reference. 1 for a frame that lost nothing along any one direction; lower for one smeared along a line. The lost
direction is the k of the minimum. Exposure, isotropic focus differences and isotropic noise cancel to first order.

Sections (each prints a table; per-frame rows go to <out dir>/whole-frames.jsonl):
  A controls: n1 against n1 at a focus offset of 0 (another member), 1, 2, 3, 5 and 10 planes (9 units each);
    a subject with strong oriented texture (the backlit slide, library pair); glints (scarab B5 and B6 against B7)
  B night 3: the survey against n1, n1 to n4 against the survey, per frame against time
  C day 2: held and furnace against the dense run 2 (positions 59676 to 59824)
  D night 2: N-stack (furnace from plane 1) against N-stack-2's held planes (1 to 25), same positions
  E day 1: B1 to B6 against B7 (25 % PC load), with each stack's PC load; night 2's probes against the control's
    probes 0 to 9 at the same position, against each probe's PC load
  F the library pairs (read only, sampled frames)
"""
import collections
import datetime
import gzip
import json
import pathlib
import sys

import numpy as np

AX = ['x', '45', 'y', '135']


def load(p):
    return [json.loads(l) for l in gzip.open(p, 'rt')]


def W(f, r):
    P = np.array(f['sec'], float)
    R = np.array(r['sec'], float)
    if len(P) != len(R) or not len(P):
        return None
    clip = np.maximum(np.array(f['clip']), np.array(r['clip']))
    G = R.sum(1)
    floor = np.percentile(G, 20)
    idx = np.where((clip <= 0) & (G >= 4 * floor))[0]
    idx = idx[np.argsort(-G[idx])][:16]
    if len(idx) < 4:
        return None
    q = np.median(P[idx] / R[idx], axis=0)
    return float(np.sqrt(q.min() / q.max())), int(q.argmin()), int(q.argmax())


def nearest(rows, focus):
    return min(rows, key=lambda r: abs(r['focus'] - focus)) if rows else None


def summary(vals):
    v = np.array([x for x in vals if x is not None])
    if not len(v):
        return 'no verdict'
    return 'n %3d  median %.3f  p10 %.3f  p1 %.3f  min %.3f' % (len(v), np.median(v), np.percentile(v, 10),
                                                                np.percentile(v, 1), v.min())


def hm(ms):
    return datetime.datetime.fromtimestamp(ms / 1000).strftime('%H:%M:%S')


def main():
    slim, r3a, lib = load(sys.argv[1]), load(sys.argv[2]), load(sys.argv[3])
    pairs = json.loads(pathlib.Path(sys.argv[4]).read_text())
    out = pathlib.Path(sys.argv[5])
    rows = slim + r3a
    by = collections.defaultdict(list)
    for r in rows:
        by[r['tag']].append(r)
    per = open(out / 'whole-frames.jsonl', 'w')

    def rec(section, f, ref, w):
        per.write(json.dumps(dict(section=section, tag=f['tag'], stack=f['stack'], frame=f['frame'],
                                  member=f['member'], ordinal=f['ordinal'], focus=f['focus'], t_ms=f['t_ms'],
                                  ref=ref['frame'] if ref else None, ref_stack=ref['stack'] if ref else None,
                                  ref_focus=ref['focus'] if ref else None,
                                  W=None if w is None else w[0], lost=None if w is None else AX[w[1]],
                                  kept=None if w is None else AX[w[2]])) + '\n')

    print('== A. controls')
    n1 = by['n1']
    m1 = {r['ordinal']: r for r in n1 if r['member'] == 1}
    for d in (0, 1, 2, 3, 5, 10):
        vals = []
        for o, r in m1.items():
            if d == 0:
                ref = [x for x in n1 if x['ordinal'] == o and x['member'] == 2]
                ref = ref[0] if ref else None
            else:
                ref = m1.get(o + d)
            if ref is None:
                continue
            w = W(r, ref)
            vals.append(None if w is None else w[0])
        print('   n1 member 1 against n1 %s: %s' % ('member 2, same plane' if d == 0 else 'member 1, %d planes (%d units) away' % (d, 9 * d), summary(vals)))
    b7 = [r for r in by['B7'] if r['member'] == 1]
    for t in ('B5', 'B6'):
        vals = []
        for r in by[t]:
            ref = nearest(b7, r['focus'])
            w = W(r, ref)
            vals.append(None if w is None else w[0])
        print('   glints: %s against B7 (scarab, nearest focus): %s' % (t, summary(vals)))

    print('== B. night 3: the survey and the beetle')
    sv = sorted(by['survey'], key=lambda r: r['t_ms'])
    n1m1 = [r for r in n1 if r['member'] == 1]
    vals = []
    for r in sv:
        if not (62599 - 30 <= r['focus'] <= 62878 + 30):
            continue
        ref = nearest(n1m1, r['focus'])
        w = W(r, ref)
        rec('B-survey-vs-n1', r, ref, w)
        vals.append(None if w is None else w[0])
    print('   survey frames (in the beetle stacks range) against n1 member 1 at nearest focus: %s' % summary(vals))
    svn = [r for r in sv if r['focus'] is not None]
    for t in ('n1', 'n2', 'n3', 'n4'):
        fr = sorted(by[t], key=lambda r: (r['t_ms'], r['member']))
        vals, lost = [], collections.Counter()
        for r in fr:
            ref = nearest(svn, r['focus'])
            w = W(r, ref)
            rec('B-' + t, r, ref, w)
            vals.append(None if w is None else w[0])
            if w is not None:
                lost[AX[w[1]]] += 1
        print('   %s against the survey: %s; lost axis %s' % (t, summary(vals), dict(lost)))
        v = [x for x in vals if x is not None]
        q = len(v) // 4
        print('      by quarters of the stack (capture order): %s; first 8 frames %s; last 8 %s' % (
            ' '.join('%.3f' % np.median(v[i * q:(i + 1) * q]) for i in range(4)),
            ' '.join('%.2f' % x for x in v[:8]), ' '.join('%.2f' % x for x in v[-8:])))

    print('== C. day 2: held and furnace against the dense run 2')
    dense = [r for r in by['dense'] if r['member'] == 1]
    lo, hi = min(r['focus'] for r in dense), max(r['focus'] for r in dense)
    for t in ('held', 'furn'):
        vals = []
        for r in by[t]:
            if not lo <= r['focus'] <= hi:
                continue
            ref = nearest(dense, r['focus'])
            w = W(r, ref)
            rec('C-' + t, r, ref, w)
            vals.append(None if w is None else w[0])
        print('   %s against dense: %s' % (t, summary(vals)))

    print('== D. night 2: N-stack against N-stack-2 planes 1 to 25 (held), same positions')
    ref2 = {r['ordinal']: r for r in by['nstack2'] if r['member'] == 1 and r['ordinal'] <= 24}
    vals = []
    for r in by['nstack1']:
        ref = ref2.get(r['ordinal'])
        if ref is None or ref['focus'] != r['focus']:
            continue
        w = W(r, ref)
        rec('D-nstack1', r, ref, w)
        vals.append(None if w is None else w[0])
    print('   N-stack (furnace running) planes 1-25: %s' % summary(vals))
    vals = []
    for r in by['nstack2']:
        if r['ordinal'] > 24 or r['member'] == 1:
            continue
        w = W(r, ref2[r['ordinal']])
        vals.append(None if w is None else w[0])
    print('   control: N-stack-2 members 2-4 against its own member 1, planes 1-25: %s' % summary(vals))

    print('== E. PC load')
    caps = json.loads(pathlib.Path('C:/strehl-scratch/impl/rig/caps/captures.json').read_text())
    caps = caps['captures'] if isinstance(caps, dict) and 'captures' in caps else caps
    pcload = {r['folder'].replace('\\', '/').split('/')[-1]: r.get('host_load_pct') for r in caps}
    for t in ('B1', 'B5', 'B6', 'B2', 'B3', 'B4'):
        vals = []
        for r in by[t]:
            ref = nearest(b7, r['focus'])
            w = W(r, ref)
            rec('E-' + t, r, ref, w)
            vals.append(None if w is None else w[0])
        print('   %s (PC load %s %%) against B7 (25 %%): %s' % (t, pcload.get(by[t][0]['stack']), summary(vals)))
    probes = [r for r in rows if r['tag'].startswith('nctl') or r['tag'].startswith('nfurn')]
    ref_rows = [r for r in probes if r['tag'].startswith('nctl') and int(r['tag'].split(':')[2]) <= 9 and r['member'] == 1]
    # one reference: per tile and sector the median of the control's probes 0-9 (member 1)
    refsec = np.median(np.array([r['sec'] for r in ref_rows]), axis=0).tolist()
    refclip = np.max(np.array([r['clip'] for r in ref_rows]), axis=0).tolist()
    ref = dict(sec=refsec, clip=refclip, frame='control probes 0-9 median', stack='-', focus=56500)
    hiL, loL = [], []
    for r in probes:
        if r['tag'].startswith('nctl') and int(r['tag'].split(':')[2]) <= 9:
            continue
        w = W(r, ref)
        L = pcload.get(r['stack'])
        rec('E-probe', r, ref, w)
        if w is None or L is None:
            continue
        (hiL if L >= 60 else loL).append((w[0], r['tag']))
    for name, v in (('PC load >= 60 %', hiL), ('PC load < 60 %', loL)):
        print('   night 2 probes, %s: %s; phases %s' % (name, summary([x for x, _ in v]),
                                                     dict(collections.Counter(t.split(':')[1] for _, t in v))))
    for ph in ('held', 'H1', 'R', 'H2'):
        v = [W(r, ref) for r in probes if r['tag'].split(':')[1] == ph and not (r['tag'].startswith('nctl') and int(r['tag'].split(':')[2]) <= 9)]
        print('      phase %s: %s' % (ph, summary([x[0] if x else None for x in v])))

    print('== F. the library pairs (stack against an earlier stack of the same subject, nearest focus)')
    lb = {(r['stack'], r['frame']): r for r in lib}
    res = collections.defaultdict(list)
    for p in pairs:
        f, r = lb.get((p['stack'], p['frame'])), lb.get((p['ref'], p['ref_frame']))
        if f is None or r is None:
            continue
        w = W(f, r)
        rec('F-lib', f, r, w)
        res[(p['stack'], p['ref'])].append((w, p['focus'] - p['ref_focus']))
    for (s, rr), v in res.items():
        ws = [x[0][0] for x in v if x[0]]
        lost = collections.Counter(AX[x[0][1]] for x in v if x[0])
        print('   %s against %s: %s; lost %s; focus offsets %s' % (s, rr, summary(ws), dict(lost),
                                                                  sorted(set(abs(x[1]) for x in v))))
    per.close()


if __name__ == '__main__':
    main()
