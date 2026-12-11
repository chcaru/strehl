"""Lane rig, night of 2026-12-10/11: the readings.

    python an.py tool <strehl.exe> <out dir>     "Measure this hold"'s comparison (`stillness powers` and
                                                 `stillness compare` of the c8b worktree's release build) on
                                                 the control and furnace series
    python an.py plain <out dir> [workers]       an independent same-shutter comparison from the RAWs (below)
    python an.py settle <out dir>                group by group against time after the furnace stopped,
                                                 from both measures

Rows come from C:/strehl-scratch/impl/rig/caps/captures.json (tags N-control, N-furnace; fields series, phase,
phase_index, probe, arm). Furnace state from C:/strehl-scratch/impl/rig-night/thermostat.jsonl (every 20 s),
switches from switches.jsonl. Phases:
  furnace  H1 probes 0-9 (held off), R probes 10-14 (released; only probes whose bracketing thermostat reads
           both say running count as "running"), H2 probes 15-29 (held off); "H2 late" = H2's last 7 min
  control  the same probe layout, heater held off throughout: a null with the furnace series' design

The plain measure (my own code, not the tool's): each RAW restored with the receiver's archive tool and
decoded with rawpy (copied inside the context); the two green lattices of the visible CFA, 128 x 128 tiles
(half-resolution), Hann window, cross-spectrum of the two lattices de-phased by their half-sample offset
(noise is independent between them), real part summed over the band 0.10-0.22 cycles per photosite (and
0.04-0.10 as a lower band), over the tile's squared mean level. A group is its four members' mean. Tiles
used: not clipped, level above 200 DN, and in the top half of band power in the reference phase (fixed
before any comparison). How it can be fooled: a level change between lattices (cancelled by the mean
normalisation), focus drift (shows as a trend inside a held phase), a lamp change (normalised).
"""
import concurrent.futures as cf
import json
import os
import pathlib
import subprocess
import sys

import numpy as np

CAPS = pathlib.Path('C:/strehl-scratch/impl/rig/caps/captures.json')
SCR = pathlib.Path(os.environ.get('STREHL_AN_LOGS') or 'C:/strehl-scratch/impl/rig-night')  # thermostat.jsonl, switches.jsonl
THERMO = SCR / 'thermostat.jsonl'
SWITCHES = SCR / 'switches.jsonl'
ARCHIVE = pathlib.Path(os.environ['LOCALAPPDATA']) / 'StrehlCaptureReceiver' / 'strehl-raw-archive.exe'


def rows(tag):
    out = [r for r in json.loads(CAPS.read_text())['captures'] if r.get('tag') == tag and r.get('session')]
    return sorted(out, key=lambda r: r['began_unix'])


def reads():
    out = []
    for line in THERMO.read_text().splitlines():
        if line.strip():
            r = json.loads(line)
            if r.get('state') is not None:
                out.append((r['unix_ms'], r['state']))
    return sorted(out)


def running_through(t0_ms, t1_ms, rd):
    before = [s for u, s in rd if u <= t0_ms]
    after = [s for u, s in rd if u >= t1_ms]
    inside = [s for u, s in rd if t0_ms < u < t1_ms]
    seq = ([before[-1]] if before else []) + inside + ([after[0]] if after else [])
    return bool(seq) and all(s == 1 for s in seq)


def probe_span(r):
    return int(r['began_unix'] * 1000), int((r['began_unix'] + r['wall_seconds']) * 1000)


def phase_sets(tag):
    """probe index -> rows (long, short), and named probe sets."""
    rs = rows(tag)
    by = {}
    for r in rs:
        by.setdefault(r['probe'], []).append(r)
    rd = reads()
    if tag == 'N-furnace':
        sets = {ph: sorted(k for k in by if by[k][0]['phase'] == ph) for ph in ('H1', 'R', 'H2')}
    else:   # the control: the furnace series' design, probes 0-9, 10-14, 15-29
        sets = {'H1': [k for k in by if k <= 9], 'R': [k for k in by if 10 <= k <= 14], 'H2': [k for k in by if k >= 15]}
    t_last = max((by[k][0]['began_unix'] for k in sets['H2']), default=0)
    sets['H2late'] = [k for k in sets['H2'] if by[k][0]['began_unix'] >= t_last - 7 * 60 + 30]
    run = []
    for k in sets['R']:
        a = min(probe_span(r)[0] for r in by[k])
        b = max(probe_span(r)[1] for r in by[k])
        if running_through(a, b, rd):
            run.append(k)
    sets['Rrun'] = run
    return by, sets


# ---------------------------------------------------------------- the tool
def tool(exe, out):
    out = pathlib.Path(out)
    pw = out / 'powers'
    pw.mkdir(parents=True, exist_ok=True)
    report = []

    def x(args, name):
        p = subprocess.run([exe] + [str(a) for a in args], capture_output=True, text=True)
        print('exit %d: %s' % (p.returncode, name), flush=True)
        if p.returncode != 0:
            print(p.stderr[-3000:])
            raise SystemExit(1)
        return p.stderr

    def powers(r):
        js = pw / ('pw-%s.json' % r['id'])
        if not js.exists():
            x(['stillness', 'powers', r['folder'], '--json', js], 'powers ' + r['id'])
        return str(js)

    def phase(kind, by, ks):
        srcs = [{'powers': powers(r)} for k in ks for r in by[k]]
        t0 = min(int(r['began_unix'] * 1000) for k in ks for r in by[k])
        return {'kind': kind, 'start_unix_ms': t0, 'sources': srcs}

    results = {}

    def compare(name, phases, settle_s=0, plant=0.0):
        spec = out / ('spec-%s.json' % name)
        spec.write_text(json.dumps({'settle_s': settle_s, 'phases': phases}, indent=1), encoding='utf-8')
        js = out / ('compare-%s.json' % name)
        args = ['stillness', 'compare', spec, '--json', js]
        if plant:
            args += ['--plant-loss', '%.6f' % plant]
        err = x(args, 'compare ' + name)
        report.append('# %s (settle %d s%s)\n%s' % (name, settle_s, ', planted loss %.4f' % plant if plant else '', err.strip()))
        r = json.loads(js.read_text(encoding='utf-8'))
        results[name] = r
        return r

    fb, fs = phase_sets('N-furnace')
    cb, cs = phase_sets('N-control')
    print('furnace sets', {k: v for k, v in fs.items()}, 'control sets', {k: v for k, v in cs.items()}, flush=True)
    # the control: the furnace series' design with the heater held off throughout
    ctl = compare('control-null', [phase('held', cb, cs['H1']), phase('released', cb, cs['R']), phase('held', cb, cs['H2'])])
    ctl2 = compare('control-R-vs-H1', [phase('held', cb, cs['H1']), phase('released', cb, cs['R'])])
    for nm, base in (('control-null', ctl), ('control-R-vs-H1', ctl2)):
        sm = [a.get('smallest') for a in base['arms']]
        if sm and sm[0]:
            spec = [phase('held', cb, cs['H1']), phase('released', cb, cs['R'])] + ([phase('held', cb, cs['H2'])] if nm == 'control-null' else [])
            compare(nm + '-plant-full', spec, plant=sm[0] * 1.02)
            compare(nm + '-plant-half', spec, plant=sm[0] * 0.5)
    # the control without its disturbed window: probes 15-19 (01:09:30-01:13:30) lost up to half the detail at
    # 1/8 s with the heater held off (plain measure); held 0-9, released 10-14, held 20-29
    clean = [k for k in cs['H2'] if k >= 20]
    cc = compare('control-clean', [phase('held', cb, cs['H1']), phase('released', cb, cs['R']), phase('held', cb, clean)])
    sm = cc['arms'][0].get('smallest')
    if sm:
        compare('control-clean-plant-full', [phase('held', cb, cs['H1']), phase('released', cb, cs['R']), phase('held', cb, clean)], plant=sm * 1.02)
        compare('control-clean-plant-half', [phase('held', cb, cs['H1']), phase('released', cb, cs['R']), phase('held', cb, clean)], plant=sm * 0.5)
    # the furnace series
    compare('furnace-measure', [phase('held', fb, fs['H1']), phase('released', fb, fs['R']), phase('held', fb, fs['H2'])])
    compare('furnace-R-vs-H1', [phase('held', fb, fs['H1']), phase('released', fb, fs['R'])])
    if fs['Rrun'] and fs['Rrun'] != fs['R']:
        compare('furnace-Rrun-vs-H1', [phase('held', fb, fs['H1']), phase('released', fb, fs['Rrun'])])
    compare('furnace-R-vs-H1-H2late', [phase('held', fb, fs['H1']), phase('released', fb, fs['R']), phase('held', fb, fs['H2late'])])
    compare('furnace-H2late-vs-H1', [phase('held', fb, fs['H1']), phase('released', fb, fs['H2late'])])
    (out / 'tool.txt').write_text('\n\n'.join(report) + '\n', encoding='utf-8')
    summary = {}
    for name, r in results.items():
        summary[name] = [{'shutter_s': a.get('shutter_s'), 'kept_b2': a['kept'][1], 'err_b2': a['err'][1], 'verdict': a['verdict'],
                          'smallest': a.get('smallest'), 'settle_s': a.get('settle_s')} for a in r['arms']]
    (out / 'tool-summary.json').write_text(json.dumps({'sets': {'furnace': fs, 'control': cs}, 'readings': summary}, indent=1))
    print('\n\n'.join(report))


# ---------------------------------------------------------------- the plain measure
T = 128


def _band_masks():
    fy = np.fft.fftfreq(T)[:, None]
    fx = np.fft.fftfreq(T)[None, :]
    r = np.hypot(fy, fx) / 2.0          # half-resolution lattice: cycles per photosite = cycles per sample / 2
    phase = np.exp(-1j * np.pi * (fx - fy))
    return [(r >= 0.04) & (r < 0.10), (r >= 0.10) & (r < 0.22)], phase


def frame_powers(straw):
    import rawpy
    tmp = SCR / 'an-raw' / (pathlib.Path(straw).parent.name + '-' + pathlib.Path(straw).name[:-6])
    tmp.mkdir(parents=True, exist_ok=True)
    subprocess.run([str(ARCHIVE), 'restore', str(straw), '--output-dir', str(tmp)], check=True, capture_output=True)
    arw = tmp / pathlib.Path(straw).name[:-len('.straw')]
    try:
        with rawpy.imread(str(arw)) as raw:
            img = raw.raw_image_visible.copy()
            black = np.array(raw.black_level_per_channel, dtype=np.float32)
            pat = raw.raw_pattern.copy()
            desc = raw.color_desc.decode()
    finally:
        arw.unlink()
        tmp.rmdir()
    g = [(y, x) for y in (0, 1) for x in (0, 1) if desc[pat[y, x]] == 'G']
    (y1, x1), (y2, x2) = g
    a = img[y1::2, x1::2].astype(np.float32) - black[pat[y1, x1]]
    b = img[y2::2, x2::2].astype(np.float32) - black[pat[y2, x2]]
    clip_a = img[y1::2, x1::2] >= 16383 - 64
    h, w = min(a.shape[0], b.shape[0]) // T * T, min(a.shape[1], b.shape[1]) // T * T
    a, b, clip_a = a[:h, :w], b[:h, :w], clip_a[:h, :w]
    if os.environ.get('AN_PLANT_BLUR'):
        # a planted loss for the control: [e, 1 - 2e, e] along x on each lattice
        e = float(os.environ['AN_PLANT_BLUR'])
        a = (1 - 2 * e) * a + e * (np.roll(a, 1, axis=1) + np.roll(a, -1, axis=1))
        b = (1 - 2 * e) * b + e * (np.roll(b, 1, axis=1) + np.roll(b, -1, axis=1))
    ny, nx = h // T, w // T
    A = a.reshape(ny, T, nx, T).transpose(0, 2, 1, 3).reshape(-1, T, T)
    B = b.reshape(ny, T, nx, T).transpose(0, 2, 1, 3).reshape(-1, T, T)
    C = clip_a.reshape(ny, T, nx, T).transpose(0, 2, 1, 3).reshape(-1, T, T).any(axis=(1, 2))
    lvl = 0.5 * (A.mean(axis=(1, 2)) + B.mean(axis=(1, 2)))
    win = np.outer(np.hanning(T), np.hanning(T)).astype(np.float32)
    fa = np.fft.fft2((A - A.mean(axis=(1, 2), keepdims=True)) * win)
    fb = np.fft.fft2((B - B.mean(axis=(1, 2), keepdims=True)) * win)
    masks, phase = _band_masks()
    # the lattices' relative offset: G at (y1, x1) and (y2, x2) in photosites, half a sample on each axis.
    dy, dx = (y1 - y2) / 2.0, (x1 - x2) / 2.0
    fy = np.fft.fftfreq(T)[:, None]
    fx = np.fft.fftfreq(T)[None, :]
    deph = np.exp(-2j * np.pi * (fy * dy + fx * dx))
    cross = fa * np.conj(fb)
    p = [np.real(cross * deph)[:, m].sum(axis=1) for m in masks]
    pm = [np.real(cross * np.conj(deph))[:, m].sum(axis=1) for m in masks]
    norm = np.maximum(lvl, 1.0) ** 2
    return {'p': [list(map(float, x / norm)) for x in p], 'p_wrong_sign': [float((x / norm).sum()) for x in pm],
            'level': list(map(float, lvl)), 'clip': list(map(bool, C))}


def group_powers(folder):
    names = sorted(pathlib.Path(folder).glob('frame-*.ARW.straw'))
    fs = [frame_powers(str(n)) for n in names]
    p = np.mean([np.array(f['p']) for f in fs], axis=0)       # (bands, tiles), members averaged
    lvl = np.mean([np.array(f['level']) for f in fs], axis=0)
    clip = np.any([np.array(f['clip']) for f in fs], axis=0)
    return {'folder': folder, 'members': len(fs), 'p': p.tolist(), 'level': lvl.tolist(), 'clip': clip.tolist(),
            'wrong_sign_total': float(np.mean([sum(f['p_wrong_sign']) for f in fs])),
            'right_sign_total': float(np.mean([np.array(f['p']).sum() for f in fs]))}


def plain(out, workers=4):
    out = pathlib.Path(out)
    gp = out / 'plain'
    gp.mkdir(parents=True, exist_ok=True)
    todo = [r for tag in ('N-control', 'N-furnace') for r in rows(tag) if not (gp / (r['id'] + '.json')).exists()]
    with cf.ProcessPoolExecutor(workers) as ex:
        futs = {ex.submit(group_powers, r['folder']): r for r in todo}
        for f in cf.as_completed(futs):
            r = futs[f]
            (gp / (r['id'] + '.json')).write_text(json.dumps(f.result()))
            print('plain', r['id'], flush=True)
    res = {}
    lines = []
    for tag in ('N-control', 'N-furnace'):
        by, sets = phase_sets(tag)
        for arm in ('long', 'short'):
            G = {k: json.loads((gp / (next(r for r in by[k] if r['arm'] == arm)['id'] + '.json')).read_text()) for k in by}
            ks = sorted(G)
            P = np.array([G[k]['p'] for k in ks])          # (groups, bands, tiles)
            L = np.array([G[k]['level'] for k in ks])
            Cl = np.array([G[k]['clip'] for k in ks]).any(axis=0)
            ref = [i for i, k in enumerate(ks) if k in sets['H1']]
            ok = (~Cl) & (L.min(axis=0) > 200)
            ref_b2 = P[ref, 1, :].mean(axis=0)
            thr = np.percentile(ref_b2[ok], 50)
            tiles = ok & (ref_b2 >= thr)
            per = P[:, :, tiles].sum(axis=2)               # (groups, bands)
            per = per / per[ref].mean(axis=0)
            sign = [G[k]['right_sign_total'] / max(abs(G[k]['wrong_sign_total']), 1e-30) for k in ks]

            def stat(name):
                idx = [i for i, k in enumerate(ks) if k in sets[name]]
                if len(idx) < 2:
                    return None
                m = per[idx].mean(axis=0)
                se = per[idx].std(axis=0, ddof=1) / np.sqrt(len(idx))
                return {'groups': len(idx), 'b1': [float(m[0]), float(se[0])], 'b2': [float(m[1]), float(se[1])],
                        'sd_b2': float(per[idx, 1].std(ddof=1))}

            st = {n: stat(n) for n in ('H1', 'R', 'Rrun', 'H2', 'H2late')}
            res['%s/%s' % (tag, arm)] = {'tiles': int(tiles.sum()), 'phases': st,
                                          'groups': [{'probe': k, 'began_unix': next(r for r in by[k] if r['arm'] == arm)['began_unix'],
                                                      'b1': float(per[i, 0]), 'b2': float(per[i, 1])} for i, k in enumerate(ks)],
                                          'right_over_wrong_sign_median': float(np.median(sign))}
            lines.append('%s %s: %d tiles; right/wrong de-phasing sign %.2f' % (tag, arm, tiles.sum(), np.median(sign)))
            for n, s in st.items():
                if s:
                    lines.append('  %-7s n %2d  B1 %.4f +- %.4f  B2 %.4f +- %.4f  (sd of a group %.4f)' % (
                        n, s['groups'], s['b1'][0], s['b1'][1], s['b2'][0], s['b2'][1], s['sd_b2']))
    (out / 'plain-summary.json').write_text(json.dumps(res, indent=1))
    (out / 'plain.txt').write_text('\n'.join(lines) + '\n')
    print('\n'.join(lines))


# ---------------------------------------------------------------- the settle
def settle(out):
    out = pathlib.Path(out)
    sw = [json.loads(x) for x in SWITCHES.read_text().splitlines() if x.strip()]
    rd = reads()
    plain_res = json.loads((out / 'plain-summary.json').read_text())
    pw = out / 'powers'
    by, sets = phase_sets('N-furnace')
    # the furnace's stop: the last running read in the series, and the switch that held it off after R
    t_first = min(r['began_unix'] for k in by for r in by[k]) * 1000
    t_last = max(r['began_unix'] + r['wall_seconds'] for k in by for r in by[k]) * 1000
    run_reads = [u for u, s in rd if s == 1 and t_first <= u <= t_last]
    stop_read = max(run_reads) if run_reads else None
    after_stop = [u for u, s in rd if stop_read and u > stop_read]
    first_idle = after_stop[0] if after_stop else None
    off_sw = [e['unix_ms'] for e in sw if e.get('event') == 'heater' and e.get('to') == 'off' and t_first <= e['unix_ms'] <= t_last]
    lines = ['furnace: last running read %s, first idle read %s, heater held off at %s (unix ms)' % (stop_read, first_idle, off_sw)]
    res = {'last_running_read_ms': stop_read, 'first_idle_read_ms': first_idle, 'off_switch_ms': off_sw, 'arms': {}}
    t_stop = first_idle or (off_sw[-1] if off_sw else None)
    for arm in ('long', 'short'):
        # the tool's per-tile numbers, summed over tiles clear in every group (series.py of the c8b review)
        gs = []
        for k in sorted(by):
            r = next(x for x in by[k] if x['arm'] == arm)
            g = json.loads((pw / ('pw-%s.json' % r['id'])).read_text(encoding='utf-8'))[0]
            gs.append((k, r, g))
        n = min(len(g['cross']) for _, _, g in gs)
        tiles = [t for t in range(n) if all(not g['clipped'][t] and g['snr_b1'][t] > 4 for _, _, g in gs)]
        v = np.array([sum(g['cross'][t][1] for t in tiles) for _, _, g in gs])
        ref = np.array([i for i, (k, _, _) in enumerate(gs) if k in sets['H1']])
        tv = v / v[ref].mean()
        sd_tool = float(tv[ref].std(ddof=1))
        pl = plain_res['N-furnace/' + arm]['groups']
        pv = np.array([q['b2'] for q in pl])
        sd_plain = float(pv[ref].std(ddof=1))
        rows_ = []
        for i, (k, r, g) in enumerate(gs):
            t = r['began_unix'] * 1000
            rows_.append({'probe': k, 't_after_stop_s': round((t - t_stop) / 1000.0, 0) if t_stop else None,
                          'tool_b2': round(float(tv[i]), 4), 'plain_b2': round(float(pv[i]), 4)})
        # recovered: from the first H2 probe after the stop such that the mean of it and the next two is within
        # two standard errors (of three groups, H1's scatter) of H1, and so for every later start
        def recovered(vals, sd):
            h2 = [i for i, (k, _, _) in enumerate(gs) if k in sets['H2']]
            lim = 1.0 - 2 * sd / np.sqrt(3)
            for j, i in enumerate(h2[:-2]):     # a start needs a full window of three groups after it
                if all(np.mean(vals[h2[q]:h2[q] + 3]) >= lim for q in range(j, len(h2) - 2)):
                    return rows_[i]['t_after_stop_s'], float(lim)
            return None, float(lim)

        rt, lt = recovered(tv, sd_tool)
        rp, lp = recovered(pv, sd_plain)
        res['arms'][arm] = {'tiles_tool': len(tiles), 'sd_h1_tool': sd_tool, 'sd_h1_plain': sd_plain, 'recovered_after_s_tool': rt,
                            'limit_tool': lt, 'recovered_after_s_plain': rp, 'limit_plain': lp, 'groups': rows_}
        lines.append('# arm %s: tool %d tiles (H1 sd %.4f), plain (H1 sd %.4f); back within 2 SE of 3 groups after %s s (tool), %s s (plain)'
                     % (arm, len(tiles), sd_tool, sd_plain, rt, rp))
        for q in rows_:
            lines.append('  probe %2d  t after stop %6s s  tool B2 %.3f  plain B2 %.3f' % (q['probe'], q['t_after_stop_s'], q['tool_b2'], q['plain_b2']))
    (out / 'settle.json').write_text(json.dumps(res, indent=1))
    (out / 'settle.txt').write_text('\n'.join(lines) + '\n')
    print('\n'.join(lines))


if __name__ == '__main__':
    op = sys.argv[1]
    if op == 'tool':
        tool(sys.argv[2], sys.argv[3])
    elif op == 'plain':
        plain(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 4)
    elif op == 'settle':
        settle(sys.argv[2])
    else:
        raise SystemExit(__doc__)
