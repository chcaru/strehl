"""Review of p4-proto, questions 1, 2 and 6: does the corrected score (no registration limit) still read a real
assembly error, does the sharpness-matched score, and does the engine-form kernel survive the drift plant?

Planted scene and groups as the lane's placebo.py (ten groups at real fitted positions, 6 textured + 12 flat
tiles, model noise). One group (index 4 of the ten, real g12's positions) is given a WRONG position for one
member while its samples sit at the true one:
  y0.1    member 3 given +0.10 photosite in y
  x0.1    member 2 given +0.10 photosite in x
  y0.05   member 3 given +0.05 photosite in y
  parity  group index 3 (real g10, member 3 at about (1.98, -1.16)) given member 3 a whole photosite nearer
          its nominal place, (0.98, -1.16): a measurement that locked on the wrong whole offset
  drift   no position error; the whole scene of group g drifts rigidly (as placebo.py) - the kernel's run
Arms: (c) the Fourier prototype, (k) the kernel prior@0.01 R 2.5 (kernel.py), (a) nominal for reference.
Scores: unbounded registration (scorefix, limit None), the prototype's 1 px limit, and the sharpness-matched
score (pairs.matched). Also noise-free: the modified group's error over signal against the truth, before and
after one rigid registration to the truth (how much of the error a free shift absorbs).

  python review_plant.py <lane p4-proto dir> <out.json> [--cases y0.1,x0.1,...] [--workers 5]
"""
import json
import multiprocessing as mp
import sys

sys.path.insert(0, sys.argv[1])
import numpy as np  # noqa: E402

from common_p4 import ea  # noqa: E402
import scorefix  # noqa: E402
import placebo  # noqa: E402
import kernel  # noqa: E402
import pairs as pairsmod  # noqa: E402

N, P = ea.N, ea.P
MOD = {'y0.1': (4, 2, (0.10, 0.0)), 'x0.1': (4, 1, (0.0, 0.10)), 'y0.05': (4, 2, (0.05, 0.0)), 'parity': (3, 2, None),
       'none': (None, None, None), 'drift': (None, None, None)}


def given_positions(pos, case):
    g, k, e = MOD[case]
    out = [p.copy() for p in pos]
    if g is not None:
        if e is None:
            out[g][k] = out[g][k] - np.array([1.0, 0.0])
        else:
            out[g][k] = out[g][k] + np.array(e)
    return out


def run(case):
    pattern, pos, truths, ntex = placebo.setup()
    rng = np.random.default_rng(100 + list(MOD).index(case))
    gpos = given_positions(pos, case)
    D = None
    if case == 'drift':
        D = np.stack([np.linspace(-0.75, 0.75, len(pos)), 0.2 * np.linspace(-0.75, 0.75, len(pos))], 1)
    nt = len(truths)
    arms = ('a', 'c', 'k')
    planes = {arm: {c: [np.zeros((nt, ea.CROP, ea.CROP), np.float32) for _ in pos] for c in ('green', 'red')} for arm in arms}
    for g, d in enumerate(pos):
        dd = d + (D[g] if D is not None else 0)
        for t in range(nt):
            crops = ea.plant_members(truths[t], dd, pattern, rng)
            o, _ = ea.assemble_tile(crops, gpos[g], pattern, False, refine_d=False)
            ok, _ = kernel.assemble_tile(crops, gpos[g], pattern, 2.5, 'prior@0.01')
            for c in ('green', 'red'):
                planes['a'][c][g][t] = o['a'][c]
                planes['c'][c][g][t] = o['c'][c]
                planes['k'][c][g][t] = ok[c]
    # noise-free error of the modified group, tile 0, against the truth, before and after a rigid registration
    nf = {}
    g = MOD[case][0]
    if g is not None:
        clean = ea.plant_members(truths[0], pos[g], pattern, rng, noise=False)
        oc, _ = ea.assemble_tile(clean, gpos[g], pattern, False, refine_d=False)
        okc, _ = kernel.assemble_tile(clean, gpos[g], pattern, 2.5, 'prior@0.01')
        o_true, _ = ea.assemble_tile(clean, pos[g], pattern, False, refine_d=False)
        for arm, img in (('c', oc['c']), ('k', okc), ('c-true-positions', o_true['c'])):
            for c in ('green', 'red'):
                tr = truths[0][c][P:N - P, P:N - P]
                im = np.asarray(img[c], float)
                sig = ea.band_mean(ea.power(tr))
                e0 = ea.band_mean(ea.power(im - tr)) / sig
                dy, dx = ea.register(tr, im)
                e1 = ea.band_mean(ea.power(ea.shift_img(im, dy, dx) - tr)) / sig
                nf['%s-%s' % (arm, c)] = {'unregistered': e0.tolist(), 'registered': e1.tolist(), 'shift': [dy, dx]}
    ti, fi = list(range(ntex)), list(range(ntex, nt))
    prs = [(i, j) for i in range(len(pos)) for j in range(i + 1, len(pos))]
    res = {'case': case, 'noise_free': nf, 'scores': {}}
    for arm in arms:
        for c in ('green', 'red'):
            for lim in (None, 1.0):
                allp, per, _ = scorefix.score(planes[arm][c], ti, fi, prs, lim)
                res['scores']['%s-%s-%s' % (arm, c, 'free' if lim is None else 'limit1')] = {'all': allp, 'per_pair': per}
            res['scores']['%s-%s-matched' % (arm, c)] = {'per_pair': matched_score(planes[arm][c], ti, fi, prs)}
    res['pairs'] = prs
    return res


def matched_score(planes, tex, flat, prs):
    out = []
    for i, j in prs:
        F = []
        for t in flat:
            a, b = np.asarray(planes[i][t], float), np.asarray(planes[j][t], float)
            ga = a[ea.M:ea.M + ea.T, ea.M:ea.M + ea.T].mean()
            b = b * (ga / b[ea.M:ea.M + ea.T, ea.M:ea.M + ea.T].mean())
            F.append((float(ga), ea.power(a - b)))
        alpha, beta, shape = ea.fit_flat(F)
        num, den = np.zeros(5), np.zeros(5)
        for t in tex:
            a, b = np.asarray(planes[i][t], float), np.asarray(planes[j][t], float)
            L = a[ea.M:ea.M + ea.T, ea.M:ea.M + ea.T].mean()
            noise = (alpha * L + beta) * shape
            s = pairsmod.stats(a, b, 1e9, noise)
            num += s[5]
            den += ea.band_mean(noise * s[6])
        out.append((num / den).tolist())
    return out


def main():
    opt = dict(zip(sys.argv[3::2], sys.argv[4::2]))
    cases = opt.get('--cases', 'none,y0.1,x0.1,y0.05,parity,drift').split(',')
    with mp.Pool(int(opt.get('--workers', 5))) as pool:
        res = pool.map(run, cases)
    json.dump(res, open(sys.argv[2], 'w'))
    f = lambda v: ' / '.join('%.2f' % x for x in v)
    for r in res:
        prs = [tuple(p) for p in r['pairs']]
        g = MOD[r['case']][0]
        print('== case', r['case'])
        for key, sc in r['scores'].items():
            per = np.array(sc['per_pair'])
            if g is not None:
                w = np.mean([per[n] for n, p in enumerate(prs) if g in p], 0)
                o = np.mean([per[n] for n, p in enumerate(prs) if g not in p], 0)
                print('  %-20s pairs with the modified group %s | other pairs %s' % (key, f(w), f(o)))
            else:
                big = [n for n, (i, j) in enumerate(prs) if abs(i - j) * 1.5 / 9 > 1.0] if r['case'] == 'drift' else []
                print('  %-20s all pairs %s%s' % (key, f(per.mean(0)), (' | pairs drifting > 1 px %s' % f(per[big].mean(0))) if big else ''))
        for key, v in r['noise_free'].items():
            print('  noise-free %-22s error/signal unregistered %s  registered %s  shift %s' % (
                key, ' / '.join('%.1e' % x for x in v['unregistered']), ' / '.join('%.1e' % x for x in v['registered']),
                np.round(v['shift'], 3).tolist()))


if __name__ == '__main__':
    main()
