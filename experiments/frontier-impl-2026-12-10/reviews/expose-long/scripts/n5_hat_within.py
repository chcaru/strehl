"""Review, night 5: the three-cornered noise with partners from the capture's own arm (B against B, A against A),
against the same with A partners for B (n5_measure.py hat). Cross-arm partners count anything B does not share with
A (local warp, the fold's different planes) as B's noise; same-arm partners count anything a repeat shares (sensor-
or plan-locked patterns) as signal. Low-signal subject tiles, level over 0.15 of the top; restoration off."""
import json, sys
import numpy as np
sys.path.insert(0, '.')
import n5_measure as N
M = N.M
tl, cls = N.classes()
top = json.loads((M.TIL / 'select.json').read_text())['meta']['top_green']
lvl = np.array([r['level'][1] for r in tl])
sel = np.where(cls['low'] & (lvl > 0.15 * top))[0]
res = {}
for kind in ('-nr', ''):
    T = {t: np.asarray(M.tiles(t + kind)[sel], np.float64) for t in ('A1', 'A2', 'A3', 'B1', 'B2', 'B3')}
    O = {t: M.own_power(T[t], t + kind, M.geom(t + kind)['scale']) for t in T}
    CC = {}
    def C(x, y):
        k = tuple(sorted((x, y)))
        if k not in CC:
            CC[k] = M.cross(T[k[0]], T[k[1]])
        return CC[k]
    P = {'A1': ('A2', 'A3'), 'A2': ('A1', 'A3'), 'A3': ('A1', 'A2'), 'B1': ('B2', 'B3'), 'B2': ('B1', 'B3'), 'B3': ('B1', 'B2')}
    n = {t: {k: O[t][k] - C(t, P[t][0])[k] * C(t, P[t][1])[k] / C(*P[t])[k] for k in M.MASK} for t in T}
    for lab, a, b in (('settled', ('A2', 'A3'), ('B2', 'B3')), ('all', ('A1', 'A2', 'A3'), ('B1', 'B2', 'B3'))):
        A = {k: sum(n[t][k] for t in a) / len(a) for k in M.MASK}
        B = {k: sum(n[t][k] for t in b) / len(b) for k in M.MASK}
        d = N.ratio(B, A, np.ones(len(sel), bool))
        res['%s %s' % (kind or 'installed', lab)] = d
        N.show('within-arm partners, B over A%s, %s' % (kind or ' installed', lab), d)
    for t in T:
        d = N.ratio(n[t], {k: sum(n[u][k] for u in ('A1', 'A2', 'A3', 'B1', 'B2', 'B3') if u[0] == t[0]) / 3 for k in M.MASK}, np.ones(len(sel), bool))
        N.show('  null: %s%s over its arm mean' % (t, kind), d)
(M.RES / 'hat-within.json').write_text(json.dumps(res, indent=1) + '\n')
