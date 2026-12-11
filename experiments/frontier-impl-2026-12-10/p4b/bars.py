"""Lane p4b: bars 1 to 3 of the brief on the engine's kernel, against lane p4-proto's Python prototype.

  python bars.py positions <out.json> [--s2 0.03 --radius 2.5,3.5,2.5]      # stillD's 30 groups, engine convention
  python bars.py design-in <positions.json> <out.json> [--s2 S --radius r,g,b] # input for `p4b-exact-probe design`
  python bars.py weights <rust-design.json>                                   # bar 2a: Rust weights vs kernel.design
  python bars.py planes <crops dir>                                           # bar 2b: Rust planes vs kernel.apply
  python bars.py noise <crops dir> <out.json>                                 # bar 3: flat-tile noise vs prediction
  python bars.py plant <crops dir> <rust-design.json> <out.json>              # bar 1: the prototype's plant, Rust weights

Positions: rig/results-memberstack-stillD.json, the scene displacement d (y, x) of each member against member 1
(member k's photosite q sees member 1's q + d); the engine's position is [-d_x, -d_y].
Crops and Rust planes: `cargo run --release -p strehl-cli --example p4b-exact-probe -- crops ...` (u16 as decoded,
tiles x 4 x 480 x 480; planes tiles x 3 x 480 x 480 f32, black subtracted).
"""
import json
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'p4-proto'))
import kernel as K  # noqa: E402
from common_p4 import ea  # noqa: E402

PATTERN = [['R', 'G1'], ['G2', 'B']]
COLOURS = ('red', 'green', 'blue')
MS = HERE.parents[1] / 'frontier-2026-12-10' / 'rig' / 'results-memberstack-stillD.json'
N, P = 480, 48


def opts(argv):
    return dict(zip(argv[::2], argv[1::2]))


def cmd_positions(out, o):
    d = json.load(open(MS))
    groups = []
    for g in d['groups']:
        pos = [[0.0, 0.0]] + [[-m['median'][1], -m['median'][0]] for m in g['members']]
        groups.append({'index': g['index'], 'pos': pos})
    res = {'groups': groups}
    if '--s2' in o:
        res['s2'] = float(o['--s2'])
    if '--radius' in o:
        res['radius'] = [float(v) for v in o['--radius'].split(',')]
    json.dump(res, open(out, 'w'), indent=1)


def d_of(pos):
    """Engine positions [x, y] -> the prototype's displacement d (y, x)."""
    return np.array([[-p[1], -p[0]] for p in pos], float)


def cmd_design_in(posf, out, o):
    g = json.load(open(posf))['groups']
    sets = [{'name': 'g%02d' % x['index'], 'pos': x['pos']} for x in g]
    sets.append({'name': 'nominal', 'pos': [[0, 0], [1, 0], [1, 1], [0, 1]]})
    sets.append({'name': 'near-parity-0.1', 'pos': [[0, 0], [0.1, 0], [1, 1], [0, 1]]})
    for x in g:
        if x['index'] == 29:
            told = [list(p) for p in x['pos']]
            told[2][1] += 0.1
            sets.append({'name': 'g29-told-0.1', 'pos': told})
            sw = [x['pos'][0], x['pos'][2], x['pos'][1], x['pos'][3]]
            sets.append({'name': 'g29-swapped', 'pos': sw})
    res = {'sets': sets, 's2': float(o.get('--s2', 0.03)),
           'radius': [float(v) for v in o.get('--radius', '2.5,3.5,2.5').split(',')]}
    if o.get('--prior') == 'flat':
        res['prior'] = 'flat'
    json.dump(res, open(out, 'w'), indent=1)


def prior_name(st):
    return 'flat' if 'Flat' in st['prior'] else 'prior@%g' % st['s2']


def cmd_weights(rf):
    r = json.load(open(rf))
    st = r['settings']
    worst, nt, missing = 0.0, 0, 0
    for s in r['sets']:
        d = d_of(s['pos'])
        for c, colour in enumerate(COLOURS):
            sites = ea.sites(PATTERN, colour)
            for p in range(4):
                ox, oy = p % 2, p // 2
                tp, w, g, e = K.design(d, sites, (oy, ox), st['radius'][c], prior_name(st))
                py = {}
                for (k, (cy, cx), (jy, jx)), wi in zip(tp, w):
                    py[(k, cx + 2 * jx - ox, cy + 2 * jy - oy)] = wi
                rust = {(t[0], t[1], t[2]): t[3] for t in s['colours'][c][p]['taps']}
                missing += len(set(py) ^ set(rust))
                for key in set(py) & set(rust):
                    worst = max(worst, abs(py[key] - rust[key]))
                    nt += 1
                gr = s['colours'][c][p]['gain']
                worst_gain = abs(gr - g)
                worst = max(worst, worst_gain)
    print('bar 2a: %d sets, %d taps compared; largest |w_rust - w_python| (and gain) %.2e; taps in one design only: %d'
          % (len(r['sets']), nt, worst, missing))
    return worst, missing


def load_crops(cd):
    meta = json.load(open(cd / 'meta.json'))
    nt = len(meta['tiles'])
    return meta, nt


def group_arrays(cd, gi, nt):
    crops = np.fromfile(cd / ('g%02d-crops.bin' % gi), np.uint16).reshape(nt, 4, N, N)
    rust = np.fromfile(cd / ('g%02d-rust.bin' % gi), np.float32).reshape(nt, 3, N, N)
    return crops, rust


def cmd_planes(cd):
    cd = pathlib.Path(cd)
    meta, nt = load_crops(cd)
    st = meta['settings']
    worst, worst_rel = 0.0, 0.0
    for g in meta['groups']:
        crops, rust = group_arrays(cd, g['index'], nt)
        d = d_of(g['pos'])
        for t in range(nt):
            cr = [crops[t, k].astype(float) - g['black'] for k in range(4)]
            for c, colour in enumerate(COLOURS):
                img, _ = K.apply(cr, d, ea.sites(PATTERN, colour), st['radius'][c], 'prior@%g' % st['s2'])
                a = img[P:N - P, P:N - P]
                b = rust[t, c, P:N - P, P:N - P].astype(float)
                diff = np.abs(a - b).max()
                worst = max(worst, diff)
                worst_rel = max(worst_rel, diff / max(np.abs(a).mean(), 1.0))
    print('bar 2b: %d groups x %d tiles x 3 colours: largest |plane_rust - plane_python| %.3e DN, %.2e of the mean signal'
          % (len(meta['groups']), nt, worst, worst_rel))
    return worst, worst_rel


def cmd_noise(cd, out):
    """Flat tiles: per pair of groups, the difference of the two assembled planes against the same for the nominal
    assembly (no resampling, `ea.nominal`), over the ratio the designs predict (their sum w^2 averaged over the
    parities; the nominal assembly's 1 for red and blue, 1/2 for green). Fixed pattern and scene cancel in each
    difference; the model's level cancels in the ratio."""
    cd = pathlib.Path(cd)
    meta, nt = load_crops(cd)
    flat = [t for t, k in enumerate(meta['kind']) if k == 'flat']
    gs = meta['groups']
    planes = {}
    noms = {}
    for g in gs:
        crops, rust = group_arrays(cd, g['index'], nt)
        planes[g['index']] = rust[flat].astype(float)
        noms[g['index']] = np.stack([np.stack([ea.nominal([crops[t, k].astype(float) for k in range(4)],
                                                          ea.sites(PATTERN, colour)) for colour in COLOURS])
                                     for t in flat])
    gain = {g['index']: np.array(g['gain']) for g in gs}
    nominal_unit = np.array([1.0, 0.5, 1.0])
    rows = []
    idx = [g['index'] for g in gs]
    for a in range(len(idx)):
        for b in range(a + 1, len(idx)):
            i, j = idx[a], idx[b]
            for c in range(3):
                pred = (gain[i][c] + gain[j][c]) / (2 * nominal_unit[c])
                for t in range(len(flat)):
                    sl = (slice(P, N - P), slice(P, N - P))
                    dk = planes[i][t, c][sl] - planes[j][t, c][sl]
                    dn = noms[i][t, c][sl] - noms[j][t, c][sl]
                    rows.append((i, j, c, t, (dk.var() / dn.var()) / pred))
    arr = np.array([r[4] for r in rows])
    res = {}
    for c in range(3):
        v = np.array([r[4] for r in rows if r[2] == c])
        # per pair: pooled over the flat tiles
        pp = {}
        for r in rows:
            if r[2] == c:
                pp.setdefault((r[0], r[1]), []).append(r[4])
        pooled = np.array([np.mean(x) for x in pp.values()])
        res[COLOURS[c]] = {'median': float(np.median(v)), 'p5': float(np.percentile(v, 5)),
                           'p95': float(np.percentile(v, 95)), 'pair_pooled_min': float(pooled.min()),
                           'pair_pooled_max': float(pooled.max()), 'pairs': len(pooled), 'tiles': len(flat)}
        print('bar 3 %-5s measured over predicted: median %.4f (5th-95th pct %.3f-%.3f over pair-tiles); pooled per '
              'pair %.4f-%.4f over %d pairs' % (COLOURS[c], res[COLOURS[c]]['median'], res[COLOURS[c]]['p5'],
                                               res[COLOURS[c]]['p95'], pooled.min(), pooled.max(), len(pooled)))
    # the series' worst design gain over its nominal (the kernel's own prediction)
    res['design_gain_over_nominal'] = {COLOURS[c]: [float(min(g['gain'][c] / g['nominal_gain'][c] for g in gs)),
                                                    float(max(g['gain'][c] / g['nominal_gain'][c] for g in gs))]
                                       for c in range(3)}
    json.dump(res, open(out, 'w'), indent=1)
    return arr


def apply_rust(crops, taps_by_parity):
    """The Rust design's weights applied to (N, N) crops (wrapping): output (N, N)."""
    out = np.zeros((N, N))
    for p in range(4):
        ox, oy = p % 2, p // 2
        acc = np.zeros((N // 2, N // 2))
        for k, dx, dy, w in taps_by_parity[p]['taps']:
            sy, sx = (oy + dy) % 2, (ox + dx) % 2
            lat = crops[int(k)][sy::2, sx::2]
            acc += w * np.roll(lat, (-((oy + dy - sy) // 2), -((ox + dx - sx) // 2)), (0, 1))
        out[oy::2, ox::2] = acc
    return out


def cmd_plant(cd, rf, out, rf_flat=None):
    """The prototype's planted control (kernel.py cmd_plant): truths from group 1's tiles, ten real position sets
    (memberstack's medians for the prototype's ten groups), model noise; arms the nominal assembly (a), the Fourier
    prototype (c) and the engine's kernel (Rust weights), with the controls that must fail."""
    cd = pathlib.Path(cd)
    meta, nt = load_crops(cd)
    rd = {s['name']: s for s in json.load(open(rf))['sets']}
    fd = {s['name']: s for s in json.load(open(rf_flat))['sets']} if rf_flat else {}
    tex = [t for t, k in enumerate(meta['kind']) if k == 'textured'][:6]
    flat = [t for t, k in enumerate(meta['kind']) if k == 'flat'][:12]
    g1 = [g for g in meta['groups'] if g['index'] == 1][0]
    crops, _ = group_arrays(cd, 1, nt)
    w = ea.taper(np.arange(N))[:, None] * ea.taper(np.arange(N))[None, :]
    lp = np.clip((0.44 - ea.FRN) / 0.04, 0, 1)
    truths = []
    for t in tex + flat:
        cr = [crops[t, k].astype(float) - g1['black'] for k in range(4)]
        tr = {}
        for colour in COLOURS:
            img = ea.nominal(cr, ea.sites(PATTERN, colour))
            mu = img[P:N - P, P:N - P].mean()
            tr[colour] = np.full((N, N), max(mu, 5.0)) if t in flat else mu + np.fft.ifft2(np.fft.fft2((img - mu) * w) * lp).real
        truths.append(tr)
    choose = [0, 2, 5, 10, 12, 16, 21, 25, 27, 29]
    rng = np.random.default_rng(7)
    arms = ['a', 'c', 'rust', 'rust-swapped'] + (['rust-flat'] if fd else [])
    planes = {arm: {c: [np.zeros((len(truths), N - 2 * P, N - 2 * P), np.float32) for _ in choose] for c in ('green', 'red')}
              for arm in arms}
    errs = {arm: {c: [] for c in ('green', 'red')} for arm in arms + ['rust-told-0.1']}
    cidx = {'red': 0, 'green': 1}
    for gi, g in enumerate(choose):
        name = 'g%02d' % g
        d = d_of(rd[name]['pos'])
        for t in range(len(truths)):
            cr = ea.plant_members(truths[t], d, PATTERN, rng)
            o, _ = ea.assemble_tile(cr, d, PATTERN, False, refine_d=False)
            crf = [np.asarray(x, float) for x in cr]
            for c in ('green', 'red'):
                planes['a'][c][gi][t] = o['a'][c]
                planes['c'][c][gi][t] = o['c'][c]
                planes['rust'][c][gi][t] = apply_rust(crf, rd[name]['colours'][cidx[c]])[P:N - P, P:N - P]
                if fd:
                    planes['rust-flat'][c][gi][t] = apply_rust(crf, fd[name]['colours'][cidx[c]])[P:N - P, P:N - P]
                if g == 29:
                    planes['rust-swapped'][c][gi][t] = apply_rust(crf, rd['g29-swapped']['colours'][cidx[c]])[P:N - P, P:N - P]
                else:
                    planes['rust-swapped'][c][gi][t] = planes['rust'][c][gi][t]
        clean = ea.plant_members(truths[0], d, PATTERN, rng, noise=False)
        oc, _ = ea.assemble_tile(clean, d, PATTERN, False, refine_d=False)
        cl = [np.asarray(x, float) for x in clean]
        trc = {c: truths[0][c][P:N - P, P:N - P] for c in ('green', 'red')}
        for c in ('green', 'red'):
            imgs = {'a': oc['a'][c], 'c': oc['c'][c], 'rust': apply_rust(cl, rd[name]['colours'][cidx[c]])[P:N - P, P:N - P]}
            if fd:
                imgs['rust-flat'] = apply_rust(cl, fd[name]['colours'][cidx[c]])[P:N - P, P:N - P]
            if g == 29:
                imgs['rust-swapped'] = apply_rust(cl, rd['g29-swapped']['colours'][cidx[c]])[P:N - P, P:N - P]
                imgs['rust-told-0.1'] = apply_rust(cl, rd['g29-told-0.1']['colours'][cidx[c]])[P:N - P, P:N - P]
            for arm, img in imgs.items():
                errs[arm][c].append(ea.band_mean(ea.power(np.asarray(img, float) - trc[c])) / ea.band_mean(ea.power(trc[c])))
        print('planted group', g, flush=True)
    ti, fi = list(range(len(tex))), list(range(len(tex), len(truths)))
    pairs = [(i, j) for i in range(len(choose)) for j in range(i + 1, len(choose))]
    res = {'arms': {}, 'plant_groups': choose}
    for arm in arms:
        for c in ('green', 'red'):
            sc = ea.score_arm(planes[arm][c], ti, fi, pairs)
            e = np.array(errs[arm][c]) if errs[arm][c] else None
            res['arms'][arm + '-' + c] = {
                'registered': sc['classes']['all pairs']['registered'], 'flat_control': sc['flat_control'],
                'flat_noise': sc['flat_noise_at_median_level'],
                'error_over_signal_max': None if e is None else e.max(0).tolist()}
    for c in ('green', 'red'):
        res['arms']['rust-told-0.1-' + c] = {'error_over_signal_max': np.array(errs['rust-told-0.1'][c]).max(0).tolist(),
                                            'rust_same_group': errs['rust'][c][choose.index(29)].tolist()}
    for c in ('green', 'red'):
        base = np.array(res['arms']['a-' + c]['flat_noise'])
        print('==', c)
        for arm in arms:
            r = res['arms'][arm + '-' + c]
            print('  %-14s registered %s | flat noise over nominal %s | noise-free error/signal max %s' % (
                arm, ' / '.join('%.2f' % v for v in r['registered']),
                ' / '.join('%.3f' % v for v in np.array(r['flat_noise']) / base),
                '-' if r['error_over_signal_max'] is None else ' / '.join('%.1e' % v for v in r['error_over_signal_max'])))
        r = res['arms']['rust-told-0.1-' + c]
        print('  g29, member 3 told 0.1 off: noise-free error/signal %s against %s told right' % (
            ' / '.join('%.1e' % v for v in r['error_over_signal_max']), ' / '.join('%.1e' % v for v in r['rust_same_group'])))
    json.dump(res, open(out, 'w'), indent=1)


if __name__ == '__main__':
    cmd, a = sys.argv[1], sys.argv[2:]
    if cmd == 'positions':
        cmd_positions(a[0], opts(a[1:]))
    elif cmd == 'design-in':
        cmd_design_in(a[0], a[1], opts(a[2:]))
    elif cmd == 'weights':
        cmd_weights(a[0])
    elif cmd == 'planes':
        cmd_planes(a[0])
    elif cmd == 'noise':
        cmd_noise(a[0], a[1])
    elif cmd == 'plant':
        cmd_plant(a[0], a[1], a[2], a[3] if len(a) > 3 else None)
