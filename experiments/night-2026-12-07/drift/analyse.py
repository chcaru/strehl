"""Is there anything to gain from a time law in per-frame placement?  (drift lane, A25/A26)

  python analyse.py <tag> <capture dir> [--withhold]

Reads the in-focus report (reports/<tag>), the capture's journal (read-only), and:
 1. reproduces the Rust final track with tsolve.py (check of the re-implementation);
 2. the full-evidence track's departure at each frame from its neighbours in focus position,
    against how far that frame sits out of time order (retakes);
 3. the joint solve with the time law: fitted A, v and how far it moves frames;
 4. (--withhold) each retake frame and a control set made featureless (its tiles removed):
    placement error of the prior alone, today's prior against the time law, against the
    full-evidence placement;
 5. the held-out census (even tiles fit, odd scored) of both arms, whole stack and per frame.
"""
import json
import math
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import tsolve as ts  # noqa: E402

S = pathlib.Path('C:/strehl-scratch/night/drift')
tag, cap = sys.argv[1], sys.argv[2]
withhold = '--withhold' in sys.argv
tau = 5.75
for a in sys.argv[3:]:
    if a.startswith('--tau='):
        tau = float(a[6:])
rep = S / 'reports' / tag
T = ts.load_tiles(rep / 'infocus-tiles.csv')
tr = ts.load_tracks(rep / 'infocus-tracks.csv')
oc = json.load(open(rep / 'infocus-outcome.json'))
kappa, model = oc['kappa'], ('poly' if oc['model'] == 'poly3' else 'track')
n = len(tr)
rust_g = tr['g']
rust_b = tr['tx'] + 1j * tr['ty']
ref = int(np.nonzero((np.abs(rust_g) < 1e-15) & (np.abs(rust_b) < 1e-12))[0][0])

# journal: per ordinal target and used time
ev = []
for line in open(pathlib.Path(cap) / 'events.jsonl', encoding='utf-8'):
    try:
        ev.append(json.loads(line))
    except Exception:
        pass
t0 = ev[0]['unix_ms']
power = [e['data'] for e in ev if e['event'] == 'camera_power']
planes = {}
for e in ev:
    if e['event'] not in ('capture_buffered', 'capture_complete'):
        continue
    d = e['data']
    if (d.get('tier') or 'base') != 'base':
        continue
    planes.setdefault(d['ordinal'], {'target': d['target'], 't': []})['t'].append((e['unix_ms'] - t0) / 60000.0)
ords = sorted(planes)
assert len(ords) == n, (len(ords), n)
pos = np.array([planes[o]['target'] for o in ords], dtype=float)
tmin = np.array([planes[o]['t'][-1] for o in ords])
retaken = np.array([len(planes[o]['t']) > 1 for o in ords])
# time out of order: the used time against the line through its neighbours' times
lag = np.zeros(n)
for k in range(n):
    nb = [q for q in (k - 1, k + 1) if 0 <= q < n]
    lag[k] = (tmin[k] - np.mean(tmin[nb])) * 60.0
on_min = None
if power:
    on_min = power[0]['on_for_s'] / 60.0
if '--plant-cold' in sys.argv:
    # a camera switched on at the journal's start: the walk of survey 2 section 3.1,
    # 7.3 photosites = 3.65 plane px, tau 5.75 min, vertical (plane px, reference -> frame)
    wplant = 1j * (-3.65) * (1 - np.exp(-tmin / 5.75))
    wplant = wplant - wplant[ref]
    ai = 1 + rust_g[T['i']]
    aj = 1 + rust_g[T['j']]
    dd = wplant[T['j']] - (aj / ai) * wplant[T['i']]
    T['dx'] = T['dx'] + dd.real
    T['dy'] = T['dy'] + dd.imag
    on_min = 0.0
    power = [{'known': True, 'on_for_s': 0, 'planted': 'cold walk'}]
    print('   PLANT: cold-camera walk; jump at each retake vs its neighbours (px):',
          [(int(k), round(abs(wplant[k] - 0.5 * (wplant[k - 1] + wplant[k + 1])), 3)) for k in np.nonzero(retaken)[0] if 0 < k < n - 1])
amp0 = 3.65  # plane px (7.3 photosites, survey 2 section 3.1) -- a prior width, not a value
sigA = amp0 * math.exp(-on_min / tau) if on_min is not None else amp0
sigA = max(sigA, 0.02)
law = {'t': tmin, 'tau': tau, 'sigA': sigA, 'sigv': 0.1}
if '--form=delta' in sys.argv:
    # the regular time of each plane: robust local line through its neighbours' times
    that = np.zeros(n)
    for k in range(n):
        lo_, hi_ = max(0, k - 5), min(n, k + 6)
        qs = [q for q in range(lo_, hi_) if q != k]
        steps = np.diff(tmin[lo_:hi_])
        c = np.median(steps)
        that[k] = np.median([tmin[q] + (k - q) * c for q in qs])
    delta = tmin - that
    law = {'form': 'delta', 't': tmin, 'delta': delta, 'on': on_min or 0.0, 'tau': tau,
           'sigA': amp0 / tau, 'sigv': 0.25}
    print('   delta form: |t - t_hat| > 5 s at frames',
          [(int(k), round(delta[k] * 60, 1)) for k in np.nonzero(np.abs(delta) * 60 > 5)[0]])
print(f'== {tag}: {n} planes, reference {ref}, kappa {kappa:.2f}, model {model}, camera power {power}, '
      f'law prior sigA {sigA:.3f} px, sigv 0.1 px/min, tau {tau} min')
print(f'   retaken planes: {list(np.nonzero(retaken)[0])}; lag s: {[round(x, 1) for x in lag[retaken]]}')

keep = T['kept'] == 1
all_rows = ts.Rows(T, keep, kappa)
print(f'   rows (kept tiles): {len(all_rows.i)}; tiles per frame min/median: '
      f'{np.bincount(np.concatenate([all_rows.i, all_rows.j]), minlength=n).min()} / '
      f'{int(np.median(np.bincount(np.concatenate([all_rows.i, all_rows.j]), minlength=n)))}')

# 1. reproduce
base = ts.solve(all_rows, n, ref, pos, model)
print(f'1. re-implementation vs Rust final track: max |db| {np.abs(base["b"] - rust_b).max():.2e} px, '
      f'max |dg| {np.abs(base["g"] - rust_g).max():.2e}')

# 2. departure from neighbours in position (cubic through k-2..k+2 without k)
def departure(b):
    dep = np.full(n, np.nan, dtype=complex)
    for k in range(2, n - 2):
        xs = np.array([pos[k - 2], pos[k - 1], pos[k + 1], pos[k + 2]])
        for part in (b.real, b.imag):
            pass
        cx = np.polyfit(xs - pos[k], b.real[[k - 2, k - 1, k + 1, k + 2]], 3)
        cy = np.polyfit(xs - pos[k], b.imag[[k - 2, k - 1, k + 1, k + 2]], 3)
        dep[k] = (b.real[k] - cx[-1]) + 1j * (b.imag[k] - cy[-1])
    return dep


dep = departure(base['b'])
okd = np.isfinite(dep.real)
norm = okd & ~retaken & (np.abs(lag) < 5)
for name, m in (('regular frames', norm), ('retaken frames', okd & retaken)):
    d = dep[m]
    print(f'2. {name} ({m.sum()}): departure x rms {np.sqrt(np.mean(d.real ** 2)):.3f}, y rms {np.sqrt(np.mean(d.imag ** 2)):.3f} px; '
          f'median |d| {np.median(np.abs(d)):.3f} px')
for k in np.nonzero(okd & retaken)[0]:
    print(f'   frame {k}: t {tmin[k]:.2f} min, lag {lag[k]:+.1f} s, departure ({dep[k].real:+.3f}, {dep[k].imag:+.3f}) px, '
          f'rate implied ({dep[k].real / lag[k] * 60:+.3f}, {dep[k].imag / lag[k] * 60:+.3f}) px/min')
# a rate from the retakes: least squares dep = rate * lag over retaken frames
m = okd & retaken & (np.abs(lag) > 5)
if m.sum():
    L = lag[m] / 60.0
    rx = np.sum(L * dep[m].real) / np.sum(L * L)
    ry = np.sum(L * dep[m].imag) / np.sum(L * L)
    sx = np.sqrt(np.mean(dep[norm].real ** 2) / np.sum(L * L))
    sy = np.sqrt(np.mean(dep[norm].imag ** 2) / np.sum(L * L))
    print(f'   walk rate read from the retakes: x {rx:+.3f} +- {sx:.3f}, y {ry:+.3f} +- {sy:.3f} plane px/min '
          f'(+- from the regular frames\' departure scatter)')

if '--scale-check' in sys.argv:
    tk = ts.solve(all_rows, n, ref, pos, 'track')
    gd = np.full(n, np.nan)
    for k in range(2, n - 2):
        xs = np.array([pos[k - 2], pos[k - 1], pos[k + 1], pos[k + 2]]) - pos[k]
        gd[k] = tk['g'][k] - np.polyfit(xs, tk['g'][[k - 2, k - 1, k + 1, k + 2]], 3)[-1]
    okg = np.isfinite(gd)
    print(f'A26. per-plane scale track: departure from neighbours, regular frames rms {1e6 * np.sqrt(np.nanmean(gd[okg & ~retaken] ** 2)):.2f} ppm; '
          f'retaken frames {[(int(k), round(1e6 * gd[k], 2), round(lag[k], 1)) for k in np.nonzero(okg & retaken)[0]]} (ppm, lag s)')
# 3. the joint solve with the law
withlaw = ts.solve(all_rows, n, ref, pos, model, law)
mv = np.abs(withlaw['b'] - base['b'])
print(f'3. time law, full evidence: A ({withlaw["A"].real:+.3f}, {withlaw["A"].imag:+.3f}) px, '
      f'v ({withlaw["v"].real:+.4f}, {withlaw["v"].imag:+.4f}) px/min; moves frames by median {np.median(mv):.4f}, '
      f'max {mv.max():.4f} px (frame {mv.argmax()}); retaken frames moved {[round(x, 3) for x in mv[retaken]]}')

# 5. census, even-fit arms
even = keep & (T['scored'] == 0)
er = ts.Rows(T, even, kappa)
e0 = ts.solve(er, n, ref, pos, model)
e1 = ts.solve(er, n, ref, pos, model, law)
c0 = ts.census_score(T, keep, e0['g'], e0['b'], n)
c1 = ts.census_score(T, keep, e1['g'], e1['b'], n)
print(f'5. held-out census score: today {c0:.4f} px, time law {c1:.4f} px; even-fit law A ({e1["A"].real:+.3f}, '
      f'{e1["A"].imag:+.3f}), v ({e1["v"].real:+.4f}, {e1["v"].imag:+.4f})')
i, j, span, ea = ts.census_per_frame(T, keep, e0['g'], e0['b'], n)
_, _, _, eb = ts.census_per_frame(T, keep, e1['g'], e1['b'], n)
worse = []
for k in range(n):
    mk = (i == k) | (j == k)
    if mk.sum() < 10:
        continue
    a_, b_ = np.median(ea[mk]), np.median(eb[mk])
    se = 1.2533 * np.std(ea[mk]) / math.sqrt(mk.sum())
    if b_ - a_ > se:
        worse.append((k, round(a_, 4), round(b_, 4), round(se, 4)))
print(f'   frames whose held-out median got worse by more than its standard error: {worse}')
rows_ = []
for k in list(np.nonzero(retaken | (np.abs(lag) > 5))[0]):
    mk = (i == k) | (j == k)
    if mk.sum() == 0:
        continue
    se = 1.2533 * np.std(ea[mk]) / math.sqrt(mk.sum())
    rows_.append((int(k), int(mk.sum()), round(float(np.median(ea[mk])), 4), round(float(np.median(eb[mk])), 4), round(float(se), 4)))
print(f'   out-of-order frames, held-out median today / law (tiles, se): {rows_}')
if '--plant-cold' in sys.argv:
    # truth: the unplanted full-evidence placement plus the plant (the plant is exact)
    print('   PLANT truth error, full evidence (|b - (b_unplanted + w)|, plane px), today / law: ' + str(
        [(int(k), round(abs(base['b'][k] - (rust_b[k] + wplant[k])), 3), round(abs(withlaw['b'][k] - (rust_b[k] + wplant[k])), 3))
         for k in np.nonzero(retaken)[0]]))
    print('   PLANT truth error, regular frames, median today / law: '
          f"{np.median(np.abs(base['b'] - (rust_b + wplant))[~retaken]):.4f} / {np.median(np.abs(withlaw['b'] - (rust_b + wplant))[~retaken]):.4f}")

if withhold:
    rng = np.random.default_rng(7)
    ctrl = sorted(rng.choice(np.nonzero(~retaken & (np.arange(n) != ref) & (np.arange(n) > 1) & (np.arange(n) < n - 2))[0],
                             size=min(8, n - 4), replace=False))
    print('4. featureless frame (its tiles removed): |placement - full evidence| at the plane corner, plane px')
    geom_c = 0.5 * (4752 + 1j * 3168)  # corner of the centred plane (approximate A7CR half-res)
    for k in list(np.nonzero(retaken)[0]) + list(ctrl):
        if k == ref:
            continue
        sel = keep & (T['i'] != k) & (T['j'] != k)
        rk = ts.Rows(T, sel, kappa)
        w0 = ts.solve(rk, n, ref, pos, model)
        w1 = ts.solve(rk, n, ref, pos, model, law)

        def err(sol):
            # displacement difference at the centre and at the corner
            pc = (1 + sol['g'][k]) * geom_c + sol['b'][k]
            pf = (1 + base['g'][k]) * geom_c + base['b'][k]
            return abs(sol['b'][k] - base['b'][k]), abs(pc - pf)
        a0, a1 = err(w0), err(w1)
        if '--plant-cold' in sys.argv:
            tb = rust_b[k] + wplant[k]
            print(f'   frame {k:3d} against the exact plant (unplanted full evidence + plant): today {abs(w0["b"][k] - tb):.3f}, law {abs(w1["b"][k] - tb):.3f} px (centre)')
        print(f'   frame {k:3d} {"retake" if retaken[k] else "regular"} lag {lag[k]:+6.1f} s: today centre {a0[0]:.3f} corner {a0[1]:.3f}; '
              f'time law centre {a1[0]:.3f} corner {a1[1]:.3f}; law A ({w1["A"].real:+.2f},{w1["A"].imag:+.2f}) v ({w1["v"].real:+.3f},{w1["v"].imag:+.3f})')
