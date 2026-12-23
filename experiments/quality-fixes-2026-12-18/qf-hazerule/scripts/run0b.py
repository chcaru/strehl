"""Stage 0b: the node form against the exact rule on the three crops, and the pass lines of expected-before-stage-0b.txt.

    python -B run0b.py run <rect 0|1|2|all> <group> <out folder>      about 5 GB; under locked.py. Groups: main, placebo, extra, all; and `after` (controls added after main was seen)
    python -B run0b.py lines <out folder>                             light; reads every json there and prints the lines

Reads the review's prep and arms and the lane's noise runs in place; writes <out>/<rect>-<group>.json (figures, and each block's own values as npz beside
it) and, for the arms in SHOW, the green of the arm as r<rect>-<name>.npy for the difference pictures.
"""
import json
import pathlib
import sys
import time

import cv2
import numpy as np

sys.dont_write_bytecode = True
E = lambda **k: ('exact', k)  # noqa: E731
N = lambda **k: ('nodes', k)  # noqa: E731
LOW = dict(lo=.35, hi=.7)
PART = '234'
# name: (form, arguments); `of` is the exact arm it is held against
MAIN = {'exact 2-base, as reviewed': (E(), None), 'exact 2-base, base once': (E(once=True), None), 'exact 2-base': (E(plain=True), None), 'exact 2-4': (E(levels=PART), None),
        'nodes2 2-base': (N(npo=2), 'exact 2-base'), 'nodes2 2-4': (N(npo=2, levels=PART), 'exact 2-4'), 'nodes4 2-base': (N(npo=4), 'exact 2-base'), 'nodes4 2-4': (N(npo=4, levels=PART), 'exact 2-4'),
        'nodes2 2-base, no split': (N(npo=2, hard=True), 'exact 2-base'), 'nodes2 2-4, no split': (N(npo=2, levels=PART, hard=True), 'exact 2-4')}
PLACEBO = {'%s, planes off %+d' % (n, d): ((MAIN[n][0][0], {**MAIN[n][0][1], 'spec': dict(deep=d)}), None) for n in ('nodes2 2-base', 'nodes2 2-4', 'exact 2-4') for d in (10, -10, 20, -20)}
EXTRA = {'exact 2-base, ramp 0.35': (E(plain=True, spec=LOW), None), 'exact 2-4, ramp 0.35': (E(levels=PART, spec=LOW), None), 'nodes2 2-base, ramp 0.35': (N(npo=2, spec=LOW), 'exact 2-base, ramp 0.35'),
         'nodes2 2-4, ramp 0.35': (N(npo=2, levels=PART, spec=LOW), 'exact 2-4, ramp 0.35'), 'exact 2-4, r0 0.4 (yardstick)': (E(levels=PART, spec=dict(r0=.4)), 'exact 2-4'),
         **{'nodes4 %s, planes off %+d' % (n, d): (N(npo=4, spec=dict(deep=d), **({'levels': PART} if n == '2-4' else {})), None) for n in ('2-base', '2-4') for d in (10, -10, 20, -20)}}
AFTER = {'nodes1 2-base, no split': (N(npo=1, hard=True), 'exact 2-base'), 'nodes2 2-base, tail 0.25': (N(npo=2, tail=.25), 'exact 2-base'), 'nodes2 2-base, tail 0.4': (N(npo=2, tail=.4), 'exact 2-base')}
SHOW = {'default', 'exact 2-base', 'exact 2-4', 'nodes2 2-base', 'nodes2 2-4', 'nodes4 2-base', 'nodes4 2-4', 'nodes2 2-4, no split'}


def run(r, group, out):
    import measures as X
    import rule as U
    import slots as S
    arms = {**(MAIN if group in ('main', 'all') else {}), **(PLACEBO if group in ('placebo', 'all') else {}), **(EXTRA if group in ('extra', 'all') else {}), **(AFTER if group == 'after' else {})}
    need = {of for _, of in arms.values() if of and of not in arms}
    arms = {**{n: MAIN[n] for n in need}, **arms}
    P = U.load(r)
    x, y, w, h = U.F.RECTS[r]
    J, J0 = U.Judge(r, 96), U.Judge(r, 192)
    R = J.R
    his = U.green(np.fromfile(U.A / ('r%d-default.f32' % r), np.float32).reshape(12, h, w))
    sig = J.rms(U.green(np.fromfile(U.A / ('n%d-default.f32' % r), np.float32).reshape(12, h, w)) - his)
    on = U.B.K.animal(U.B.z['L'])[R.s]
    inner = np.zeros(on.shape, bool)
    inner[(12 if y else 0):(None if y + h >= 3168 else -12), 12:-12] = 1
    px = lambda b: np.repeat(np.repeat(b, 16, 0), 16, 1)  # noqa: E731
    body = px(on & inner)
    held = R.use & (R.kd > .8) & (R.L < 60)
    B = dict(lost=J0.R.lost, other=R.use & (R.kd < .6) & ~J0.R.lost, under=J0.R.use & (R.kd < .6), held=held, held0=J0.R.held, sig=sig, bx=R.bx, by=R.by)
    M = {q: P['e0_%d' % q].amax(0).numpy() for q in (2, 3, 4)}
    big = {q: np.repeat(np.repeat(m, 1 << q, 0), 1 << q, 1)[:h, :w] for q, m in M.items()}
    v = U.arm(P)
    g0 = U.green(v)
    if r == 2:          # the review's ground and its ring (t2.py)
        gr = px(~cv2.dilate(on.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool) & inner)
        _, lab = cv2.connectedComponents((cv2.GaussianBlur(g0, (0, 0), 1) > 10 * np.median(g0[gr])).astype(np.uint8))
        hit = np.unique(lab[body])
        dist = cv2.distanceTransform((~np.isin(lab, hit[hit > 0])).astype(np.uint8), cv2.DIST_L2, 5) * 2
        ok = np.zeros(dist.shape, bool)
        ok[192:-192, 192:-192] = 1
        ring = (dist >= 1) & (dist <= 12) & ok
    res, G = {}, {}
    order = [('default', (None, None))] + sorted(arms.items(), key=lambda a: a[1][1] is not None)
    for n, (form, of) in order:
        t0 = time.time()
        if form:
            kw = dict(form[1])
            spec = kw.pop('spec', {})
            v = U.arm(P, {**U.III, **spec}, **kw) if form[0] == 'exact' else S.arm(P, spec, **kw)
        g = U.green(v)
        k, e, f = J(g)
        if n in SHOW or n in {a for _, a in arms.values()}:
            G[n] = g
        if n in SHOW and group in ('main', 'all'):
            np.save(out / ('r%d-%s.npy' % (r, n.replace(' ', '_').replace(',', ''))), g.astype(np.float32))
        B['k ' + n], B['e ' + n], B['f ' + n], B['m ' + n] = k, e, f, J.rms(g - g0)
        o = res[n] = dict(black=int(((v <= 0).any(0) & body).sum()), seconds=round(time.time() - t0, 1), of=of)
        if r == 2:
            o.update(ground=float(np.median(g[gr])), ground999=float(np.percentile(g[gr], 99.9)), ring=float(g[ring].sum()))
        if of:
            B['d ' + n] = J.rms(g - G[of])
            npo = form[1].get('npo', 2)
            where = {q: px(held) & (big[q] / 2 > 1.4) for q in big}
            o['lines'] = {q: X.span(g, G[of], big[q], where[q], npo) for q in big}
        print('r%d %-34s %5.1f s, black %d' % (r, n, o['seconds'], o['black']), flush=True)
    np.savez(out / ('r%d-%s.npz' % (r, group)), **B)
    json.dump(res, open(out / ('r%d-%s.json' % (r, group)), 'w'), indent=1)


def lines(out):
    med = lambda v: float(np.median(v))  # noqa: E731
    res, B = {}, {}
    for r in (0, 1, 2):
        for f in sorted(out.glob('r%d-*.json' % r)):
            for n, o in json.load(open(f)).items():
                res.setdefault(n, {})[r] = o
            z = np.load(f.with_suffix('.npz'))
            B.setdefault(r, {}).update({k: z[k] for k in z.files})
    pool = lambda k, c, rs=(0, 1, 2): np.concatenate([B[r][k][B[r][c]] for r in rs])  # noqa: E731
    n_other, n_held = len(pool('k default', 'other')), len(pool('k default', 'held'))
    print('unjudged blocks: %d (the review had 406), held dark: %d (5217)' % (n_other, n_held))
    F = {}
    for n in res:
        if len(res[n]) < 3:
            print('%s: only crops %s, left out' % (n, sorted(res[n])))
            continue
        o = F[n] = dict(E=med(pool('e ' + n, 'other')), light=med(np.abs(pool('f ' + n, 'other'))), kept=[med(B[r]['k ' + n][B[r]['lost']]) for r in (0, 1)], Elost=[med(B[r]['e ' + n][B[r]['lost']]) for r in (0, 1)],
                        under=[med(B[r]['e ' + n][B[r]['under']]) for r in (0, 1)], held=[med(np.abs(B[r]['f ' + n][B[r]['held0']])) for r in (0, 1)], black=[res[n][r]['black'] for r in (0, 1, 2)],
                        **{k: res[n][2][k] for k in ('ground', 'ground999', 'ring')}, of=res[n][0]['of'])
        s, mv = pool('sig', 'held'), pool('m ' + n, 'held')
        worse = (mv > s) & ((np.abs(pool('f ' + n, 'held')) - np.abs(pool('f default', 'held')) > .02) | (pool('e ' + n, 'held') - pool('e default', 'held') > .05))
        o['further'] = float(worse.mean())
        print('%-36s E %.3f light %.4f | lost: kept %.2f %.2f, E %.2f %.2f | under 0.6: E %.2f %.2f | held: further %.2f %%, light off %.3f %.3f | black %s | ground %.3f, 99.9 %% %.3f, ring %.3f' % (
            n, o['E'], o['light'], *o['kept'], *o['Elost'], *o['under'], 100 * o['further'], *o['held'], o['black'], *(o[k] / res['default'][2][k] for k in ('ground', 'ground999', 'ring'))))
    print()
    verdict = {}
    for n, o in F.items():
        if o['of']:
            x = F[o['of']]
            d, s = pool('d ' + n, 'held'), pool('sig', 'held')
            span = [res[n][r]['lines'][q] for r in (0, 1, 2) for q in ('2', '3', '4')]
            wide = n.split(',')[0].endswith('base')
            L = {'1 E': (o['E'], '<=', .11 if wide else x['E'] + .01), '1 light': (o['light'], '<=', .052 if wide else x['light'] + .005), '2 held further off': (o['further'], '<=', .02),
                 **{'2 black r%d' % r: (o['black'][r], '<=', 1.02 * x['black'][r]) for r in (0, 1, 2)}, '2 ground': (abs(o['ground'] / x['ground'] - 1), '<=', .02),
                 '2 ground 99.9 %': (abs(o['ground999'] / x['ground999'] - 1), '<=', .02), '2 ring': (o['ring'] / x['ring'], '<=', 1.02),
                 '3 held blocks over half the noise from the exact rule': (float((d > .5 * s).mean()), '<=', .05), '3 lines, widest of nine': (float(np.nanmax(span)), '<=', .005)}
        elif 'planes off' in n:
            z = F['default']
            L = {'4 fails: E of blocks under 0.6, least over default': (min(a / b for a, b in zip(o['under'], z['under'])), '>=', .95), '4 fails: held further off': (o['further'], '>', .02)}
        else:
            continue
        ok = {k: (a <= b if c == '<=' else a >= b if c == '>=' else a > b) for k, (a, c, b) in L.items()}
        verdict[n] = all(ok.values())
        print('%-36s %s' % (n, ('all lines hold' if 'planes off' not in n else 'fails, as it must') if verdict[n] else 'NOT: ' + '; '.join('%s %.4g (line %s %.4g)' % (k, L[k][0], L[k][1], L[k][2]) for k in L if not ok[k])))
        if o['of']:
            print('      ' + '; '.join('%s %.4g (%s %.4g)' % (k, *v) for k, v in L.items()))
    a, b = F.get('nodes2 2-base'), F.get('nodes2 2-4')
    if a and b:
        same = abs(a['E'] - b['E']) <= .01 and abs(a['light'] - b['light']) <= .005
        print('\nlevels: E %.3f (to the base) and %.3f (2 to 4), light %.4f and %.4f: %s' % (a['E'], b['E'], a['light'], b['light'], 'equal by the line written beforehand, so 2 to 4' if same else 'not equal by the line written beforehand'))
    json.dump(dict(figures=F, verdict=verdict), open(out / 'lines.json', 'w'), indent=1)


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        o = pathlib.Path(sys.argv[4])
        o.mkdir(parents=True, exist_ok=True)
        for q in ((0, 1, 2) if sys.argv[2] == 'all' else (int(sys.argv[2]),)):
            run(q, sys.argv[3], o)
    else:
        lines(pathlib.Path(sys.argv[2]))
