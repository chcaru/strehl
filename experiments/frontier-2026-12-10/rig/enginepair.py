"""The equal-capture-time pair, rendered by the engine: 1 s at step 6 against 3.2 s at step 13.

    python enginepair.py merge <tag>                    one stack folder from a tag's chunks (hard links)
    python enginepair.py render <tag> [KEY=VALUE ...]   even and odd half-stack masters of the joined stack
    python enginepair.py measure <out.json>             the tables of one arm, added to the JSON
    python enginepair.py gate                           the pixel-shift gate per stack and chunk, from the logs

    EP_ARM names the arm (the renders are out/ep<ARM>-<tag>-<even|odd>):
      (unset)     fold only: STREHL_OPTICAL_RESTORE=off, the engine's default handling of four-shot groups
      -member1    fold only, render with STREHL_PIXEL_SHIFT=member1 (every group folded as its first shot)
      -measured   fold only, render with STREHL_PIXEL_SHIFT_ASSEMBLY=measured (every group from measured positions)
      -shipped    restoration on, as the desktop renders

Why. exposure.md 4b measured what the two stacks HOLD in a fold-free unit that reads one member of each
group. It cannot see how the engine places a group's four shots, what its gate refuses, or what its fold
makes of the planes. Here the engine renders both stacks and the unit is the audit's half-stack one.

merge. The engine stacks one folder and a dense stack was captured as chunks (the host's storage bound).
Rendering per chunk leaves almost nothing to compare: a 256 px tile on this surface spans about 330 lens
units of depth and a 1 s chunk spans 180. So the chunks of a tag are joined into
C:/strehl-scratch/frontier/rig/enginepair/<tag>/: every frame's archive hard-linked under a new ordinal
name, the journal's capture_buffered events rewritten with the new names and plane numbers (what the
engine binds files by: pixel-shift-cmd.rs `all_groups`), the receipts renamed alike, the first chunk's
manifest with the positions joined. File bytes and SHA-256 are untouched and nothing is written under
caps/. The chunks were shot back to back; the engine's own alignment places every plane, as in any stack.

render. `STREHL_FRAME_PARITY=even|odd` through rig/render.py (the desktop's settings, private cache per
stack folder, render.lock per render): the environment of fusion.md 3.5's "engine fold, half-stacks" row.
Each half is folded in the whole stack's solved geometry. The halves are at twice the capture's step:
12 units for the 1 s stack, 26 for the 3.2 s stack.

measure. Green of the two half masters, Hann window, per band: signal = the real cross-spectrum of the
two halves, noise = auto - cross, both over the tile's squared mean (contrast power), pooled over tiles
as sum / sum, bootstrap over tiles. Ratios are long over dense on the same tiles.
Set A: the reductions' 256 px tiles, unclipped in both stacks, lit (100 DN at 1 s), the reductions'
through-focus peak (B1) at least 40 units inside the span in both stacks and the curve under a quarter of
its peak at both ends of the span (the tile's detail is in focus inside the stack), peak signal over
8 x one plane's noise in the 1 s stack. Few tiles pass, because the surface slopes.
Set B: 128 px tiles over the whole frame, chosen by a rule that is the same for both stacks and reads
signal only (cross power is not biased by noise): both stacks' cross power in 0.06-0.15 and in 0.23-0.30
cycles/px over a tenth of set A's median. More tiles; neighbours are not independent, so its intervals
are too narrow.
The ring 0.44-0.50 cycles/px is above what the optics pass here: with the restoration off it must read
no signal, and its noise is sensor noise as the fold delivers it.

Controls (printed first for every arm). (1) Lit tiles with no in-focus detail anywhere in the span, and
ground tiles: cross power against their own noise and, in absolute units, against set A's signal.
(2) A half master against itself: noise zero. (3) The even half of one tile against the odd half of
another: zero cross power. (4) On the lit tiles without detail the fold averages, so the noise ratio of
the two stacks must follow the open-shutter time when every group is handled alike (the member-1 arm).

How it can be fooled.
- `auto - cross` of two half-stack masters is not sensor noise alone. It also holds what the two
  elections chose differently, any misplacement between the halves, and every difference between the
  kinds of plane a half is made of (gate-assembled, rebuilt, single shot). It is what the picture
  carries, but the ratio is not a photon count. With every group folded as one demosaiced shot the
  term is mostly the demosaicing differing from plane to plane, which falls with the number of planes
  and not with the light, so that arm favours the dense stack on detail whatever the exposure.
- Whatever is fixed on the sensor and common to both halves (pixel response, demosaicing pattern)
  reads as signal. It is 1e-5 or less of set A's signal power here, but it is why lit tiles without
  detail do not read exactly zero against their own, very small, noise.
- The halves are at step 12 and step 26. The finest band's coherent width here is 43 to 45 units, so
  the long stack's halves sit at 0.59 of it (up to 4 % of amplitude at worst). The full stacks differ
  less. The delivered-signal rows show the size.
- With the restoration on (square-root domain, noise-adaptive) the ring above the optics is no longer
  free of signal, and the restoration's gain follows the stack's noise, so that arm mixes two things.
- The stacks were shot 70 minutes apart: focus drifted 1.3 to 3.2 planes, the lamp was unsteady during
  the 1 s stack and steady during the 3.2 s one. Tiles are compared by position, not registered.
- The 1 s stack was shot in four runs and the 3.2 s stack in two; the lens approached each run's first
  position afresh. Whether a join costs anything was not tested.
- A linear master's green is a matrix mix of the camera's channels.
- One subject, one aperture, one night; a surface that slopes about 1.3 units a pixel.
"""
import json
import os
import pathlib
import re
import subprocess
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
RIG = pathlib.Path('C:/strehl-scratch/frontier/rig')
WORK = RIG / 'enginepair'
CAPS = RIG / 'captures.json'
TAGS = ('dense-f8', 'dense-f8-long')
SECONDS = {'dense-f8': 872.0, 'dense-f8-long': 890.0}       # capture time from the journals (exposure.md 4b)
T = 256
ARM = os.environ.get('EP_ARM', '')       # '' = the default assembly; '-member1', '-measured' name the other arms' renders
BANDS = {'B1 0.06-0.15': (0.06, 0.15), 'B2 0.15-0.30': (0.15, 0.30), 'B3 0.30-0.50': (0.30, 0.50),
         'F2 0.15-0.23': (0.15, 0.23), 'F3 0.23-0.30': (0.23, 0.30),
         'N 0.44-0.50': (0.44, 0.50)}     # above what the optics pass here: sensor noise as delivered, no signal


def rows(tag):
    return [x for x in json.loads(CAPS.read_text())['captures'] if x['tag'] == tag]


def merge(tag):
    dst = WORK / tag
    dst.mkdir(parents=True, exist_ok=True)
    events, receipts, positions = [], [], []
    plane0 = file0 = 0
    seq = 0
    first_manifest = None
    for row in rows(tag):
        src = pathlib.Path(row['folder'])
        man = json.loads((src / 'manifest.json').read_text(encoding='utf-8'))
        first_manifest = first_manifest or man
        rename = {}
        nplanes = nfiles = 0
        for line in (src / 'events.jsonl').open(encoding='utf-8'):
            if not line.strip():
                continue
            e = json.loads(line)
            if e['event'] not in ('capture_buffered', 'capture_complete'):
                continue
            for f in e['data']['response']['files']:
                n = int(re.match(r'frame-(\d+)\.ARW$', f['name']).group(1))
                new = 'frame-%06d.ARW' % (n + file0)
                rename[f['name']] = new
                f['name'] = new
                nplanes = max(nplanes, f['plane'])
                nfiles = max(nfiles, n)
                f['plane'] += plane0
            if 'ordinal' in e['data']:
                e['data']['ordinal'] += plane0
            seq += 1
            e['sequence'] = seq
            events.append(e)
        for line in (src / 'transfer-receipts.jsonl').open(encoding='utf-8'):
            if not line.strip():
                continue
            r = json.loads(line)
            if r.get('logical_name') in rename:
                r['logical_name'] = rename[r['logical_name']]
                receipts.append(r)
        for old, new in rename.items():
            a, b = src / (old + '.straw'), dst / (new + '.straw')
            if not b.exists():
                os.link(a, b)
        positions += man['focus_positions']
        plane0 += nplanes
        file0 += nfiles
    first_manifest['focus_positions'] = positions
    first_manifest['planned_planes'] = plane0
    first_manifest['planned_raws'] = file0
    first_manifest['merged_from'] = [r['folder'] for r in rows(tag)]
    (dst / 'manifest.json').write_text(json.dumps(first_manifest, indent=1), encoding='utf-8')
    with (dst / 'events.jsonl').open('w', encoding='utf-8', newline='\n') as f:
        for e in events:
            f.write(json.dumps(e, separators=(',', ':')) + '\n')
    with (dst / 'transfer-receipts.jsonl').open('w', encoding='utf-8', newline='\n') as f:
        for r in receipts:
            f.write(json.dumps(r, separators=(',', ':')) + '\n')
    print(tag, 'merged:', plane0, 'planes,', file0, 'files ->', dst)


def render(tag, extra):
    fold_only = [] if ARM == '-shipped' else ['STREHL_OPTICAL_RESTORE=off']       # '-shipped': restoration as the desktop runs it
    for par in ('even', 'odd'):
        name = 'ep%s-%s-%s' % (ARM, tag, par)
        if (RIG / 'out' / name / 'master.tiff').exists():
            print(name, 'exists')
            continue
        p = subprocess.run([sys.executable, str(HERE / 'render.py'), name, str(WORK / tag), '--master',
                            'STREHL_FRAME_PARITY=' + par, *fold_only, *extra], capture_output=True, text=True)
        print(name, 'exit', p.returncode, p.stdout.strip()[-300:], p.stderr.strip()[-300:], flush=True)


# ------------------------------------------------------------------------------------------ measure
def ring_masks(t):
    f = np.fft.fftfreq(t)
    r = np.hypot(f[:, None], f[None, :])
    return [(r >= lo) & (r < hi) for lo, hi in BANDS.values()]


def spectra(e, o, masks, win):
    """Per band: cross (signal) and auto - cross (noise) contrast power of two tiles, and the level."""
    m = 0.5 * (e.mean() + o.mean())
    E = np.fft.fft2((e - e.mean()) * win)
    O = np.fft.fft2((o - o.mean()) * win)
    cross = (E * np.conj(O)).real
    auto = 0.5 * (np.abs(E) ** 2 + np.abs(O) ** 2)
    norm = (win ** 2).sum() * m * m
    return np.array([cross[k].sum() / norm for k in masks]), np.array([(auto[k] - cross[k]).sum() / norm for k in masks]), m


def halves(tag):
    import tifffile
    e = tifffile.memmap(str(RIG / 'out' / ('ep%s-%s-even' % (ARM, tag)) / 'master.tiff'))
    o = tifffile.memmap(str(RIG / 'out' / ('ep%s-%s-odd' % (ARM, tag)) / 'master.tiff'))
    assert e.shape == o.shape == (24 * T + (e.shape[0] - 24 * T), e.shape[1], 3) and e.shape[1] >= 37 * T, (e.shape, o.shape)
    return e, o


def table(e, o, origins, t):
    """signal, noise (tiles x bands) and level for tiles of size t at origins (y, x)."""
    masks = ring_masks(t)
    win = np.outer(np.hanning(t), np.hanning(t))
    sig, noi, lev = [], [], []
    for y, x in origins:
        a = np.asarray(e[y:y + t, x:x + t, 1], np.float64)
        b = np.asarray(o[y:y + t, x:x + t, 1], np.float64)
        s, n, m = spectra(a, b, masks, win)
        sig.append(s)
        noi.append(n)
        lev.append(m)
    return np.array(sig), np.array(noi), np.array(lev)


def half_shift(e, o, origins, t):
    """Median and 90th percentile of the shift (px) between the two halves, per tile: the peak of their
    correlation in 0.06-0.30 cycles/px, refined by a parabola. A shift costs cross power and reads as noise."""
    f = np.fft.fftfreq(t)
    r = np.hypot(f[:, None], f[None, :])
    band = (r >= 0.06) & (r < 0.30)
    win = np.outer(np.hanning(t), np.hanning(t))
    out = []
    for y, x in origins:
        a = np.asarray(e[y:y + t, x:x + t, 1], np.float64)
        b = np.asarray(o[y:y + t, x:x + t, 1], np.float64)
        c = np.fft.ifft2(np.fft.fft2((a - a.mean()) * win) * np.conj(np.fft.fft2((b - b.mean()) * win)) * band).real
        iy, ix = np.unravel_index(np.argmax(c), c.shape)

        def sub(m1, m0, p1):
            d = m1 - 2 * m0 + p1
            return 0.0 if d == 0 else 0.5 * (m1 - p1) / d

        dy = sub(c[iy - 1, ix], c[iy, ix], c[(iy + 1) % t, ix]) + (iy if iy < t // 2 else iy - t)
        dx = sub(c[iy, ix - 1], c[iy, ix], c[iy, (ix + 1) % t]) + (ix if ix < t // 2 else ix - t)
        out.append(np.hypot(dy, dx))
    return float(np.median(out)), float(np.percentile(out, 90))


def pooled(sig, noi, n=400, seed=1):
    rng = np.random.default_rng(seed)
    r = sig.sum(0) / noi.sum(0)
    bs = []
    for _ in range(n):
        j = rng.integers(0, len(sig), len(sig))
        bs.append(sig[j].sum(0) / noi[j].sum(0))
    lo, hi = np.percentile(bs, [2.5, 97.5], axis=0)
    return r, lo, hi


def compare(a, b, tsec, n=400, seed=2):
    """b over a on the same tiles: signal-to-noise power, delivered signal power, noise power as delivered."""
    (sa, na), (sb, nb) = a, b
    rng = np.random.default_rng(seed)

    def ratio(j):
        return np.array([(sb[j].sum(0) / nb[j].sum(0)) / (sa[j].sum(0) / na[j].sum(0)), sb[j].sum(0) / sa[j].sum(0), nb[j].sum(0) / na[j].sum(0)])

    full = ratio(np.arange(len(sa)))
    bs = np.array([ratio(rng.integers(0, len(sa), len(sa))) for _ in range(n)])
    lo, hi = np.percentile(bs, [2.5, 97.5], axis=0)
    out = {}
    for i, name in enumerate(('signal_to_noise_power', 'delivered_signal_power', 'noise_power_as_delivered')):
        out[name] = {'ratio': full[i].tolist(), 'lo': lo[i].tolist(), 'hi': hi[i].tolist()}
    out['signal_to_noise_power_per_capture_second'] = (full[0] * tsec).tolist()
    out['delivered_signal_amplitude'] = np.sqrt(np.maximum(full[1], 0)).tolist()
    return out


def show(title, cmp_):
    print(title)
    for name in ('signal_to_noise_power', 'delivered_signal_power', 'noise_power_as_delivered'):
        v = cmp_[name]
        print('  %-26s %s' % (name, '  '.join('%.3f [%.2f, %.2f]' % (v['ratio'][k], v['lo'][k], v['hi'][k]) for k in range(len(BANDS)))))
    print('  %-26s %s' % ('per capture second', '  '.join('%.3f' % v for v in cmp_['signal_to_noise_power_per_capture_second'])))
    print('  %-26s %s' % ('delivered amplitude', '  '.join('%.3f' % v for v in cmp_['delivered_signal_amplitude'])))


def measure(out):
    import planphotons as P
    tsec = SECONDS[TAGS[0]] / SECONDS[TAGS[1]]
    print('bands:', '  '.join(BANDS))
    # ---- set A: the reductions' 256 px grid, strict
    D = {}
    for tag in TAGS:
        pos, S, N, L, C, _ = P.load(tag)
        s = S[..., 0]
        pk = np.nanmax(s, 0)
        ppos = pos[np.nanargmax(s, 0)]
        ends = np.maximum(np.nanmean(s[:4], 0), np.nanmean(s[-4:], 0))
        D[tag] = {'clip': C.max(0) == 0, 'inside': (ppos >= pos[0] + 40) & (ppos <= pos[-1] - 40), 'endr': ends / pk,
                  'snr': pk / np.nanmedian(N[..., 0], 0), 'lv': np.nanmedian(L, 0)}
    a, b = D[TAGS[0]], D[TAGS[1]]
    unclipped = a['clip'] & b['clip']
    okA = unclipped & a['inside'] & b['inside'] & (a['endr'] < 0.25) & (b['endr'] < 0.25) & (a['snr'] > 8) & (a['lv'] >= 100)
    flat = unclipped & (a['snr'] < 1.0) & (b['snr'] < 1.0) & (a['lv'] >= 100)          # lit, no in-focus detail in the span
    ground = unclipped & (a['lv'] < 15)
    oriA = [(int(iy) * T, int(ix) * T) for iy, ix in np.argwhere(okA)]
    res = {'arm': ARM or 'default', 'bands': list(BANDS), 'seconds': SECONDS, 'set_A': {'tile_px': T, 'tiles': len(oriA), 'origins': oriA},
           'controls': {}, 'stacks': {}}
    H = {tag: halves(tag) for tag in TAGS}
    tabA = {}
    for tag in TAGS:
        e, o = H[tag]
        sig, noi, lev = table(e, o, oriA, T)
        tabA[tag] = (sig, noi)
        r, lo, hi = pooled(sig, noi)
        shift = half_shift(e, o, oriA, T)
        res['stacks'][tag] = {'set_A': {'level_master_units': float(np.median(lev)), 'snr_half_stack': r.tolist(), 'lo': lo.tolist(), 'hi': hi.tolist(),
                                        'signal_contrast_power': sig.sum(0).tolist(), 'noise_contrast_power': noi.sum(0).tolist(),
                                        'half_to_half_shift_px_median_p90': list(shift)}}
        print('%s set A (%d tiles of 256 px): half-stack signal-to-noise power  %s   level %.4f   halves apart %.3f px median, %.3f at p90' % (
            tag, len(oriA), '  '.join('%.1f' % v for v in r), float(np.median(lev)), shift[0], shift[1]))
        # controls
        c = {}
        for name, mask in (('lit_no_detail', flat), ('ground', ground)):
            ori = [(iy * T, ix * T) for iy, ix in np.argwhere(mask)][:80]
            if ori:
                cs, cn, cl = table(e, o, ori, T)
                keep = cl > 0
                # in absolute units too: a control tile's own level is not the subject's, and on averaged,
                # defocused ground the noise is tiny, so a ratio there says little about the selected tiles
                share = np.median(cs[keep] * cl[keep, None] ** 2, 0) / np.median(sig * lev[:, None] ** 2, 0)
                c[name] = {'tiles': int(keep.sum()), 'signal_over_noise': (cs[keep].sum(0) / cn[keep].sum(0)).tolist(),
                           'cross_power_over_set_A_signal_power': share.tolist(),
                           'noise_contrast_power_median': np.median(cn[keep], 0).tolist(), 'level': float(np.median(cl[keep]))}
        same_s, same_n, _ = table(e, e, oriA, T)
        c['same_half_noise_over_signal_max'] = float(np.max(np.abs(same_n / np.maximum(same_s, 1e-30))))
        shifted = oriA[len(oriA) // 2:] + oriA[:len(oriA) // 2]
        masks, win = ring_masks(T), np.outer(np.hanning(T), np.hanning(T))
        null = []
        for (y, x), (y2, x2) in zip(oriA, shifted):
            s2, _, _ = spectra(np.asarray(e[y:y + T, x:x + T, 1], np.float64), np.asarray(o[y2:y2 + T, x2:x2 + T, 1], np.float64), masks, win)
            null.append(s2)
        c['other_tile_cross_over_signal'] = (np.array(null).sum(0) / sig.sum(0)).tolist()
        res['controls'][tag] = c
        for name in ('lit_no_detail', 'ground'):
            if name in c:
                print('   control %-13s (%d tiles): cross over its own noise %s; cross over set A signal (absolute) %s' % (
                    name, c[name]['tiles'], ' / '.join('%+.3f' % v for v in c[name]['signal_over_noise']),
                    ' / '.join('%.0e' % v for v in c[name]['cross_power_over_set_A_signal_power'])))
        print('   control: a half against itself, noise over signal %.1e; even half against another tile\'s odd half %s' % (
            c['same_half_noise_over_signal_max'], ' / '.join('%+.4f' % v for v in c['other_tile_cross_over_signal'])))
    res['set_A']['long_over_dense'] = compare(tabA[TAGS[0]], tabA[TAGS[1]], tsec)
    # sensor noise as the fold delivers it where there is nothing to elect: lit tiles without detail
    fl = [np.array(res['controls'][tag]['lit_no_detail']['noise_contrast_power_median']) for tag in TAGS]
    res['noise_long_over_dense_on_lit_tiles_without_detail'] = (fl[1] / fl[0]).tolist()
    print('noise contrast power, long over dense, lit tiles without detail: %s' % '  '.join('%.3f' % v for v in fl[1] / fl[0]))
    show('SET A: long over dense, %d tiles of 256 px' % len(oriA), res['set_A']['long_over_dense'])

    # ---- set B: 128 px tiles over the whole frame, chosen on the two stacks' SIGNAL alike (cross power is
    # unbiased by noise, and a rule that is symmetric in the stacks cannot favour one): unclipped parent tile,
    # both stacks' B1 signal and both stacks' fine signal (0.23-0.30) over a tenth of set A's median.
    t = 128
    hh, ww = H[TAGS[0]][0].shape[:2]
    oriB = [(y, x) for y in range(0, hh - t + 1, t) for x in range(0, ww - t + 1, t)
            if y // T < 24 and x // T < 37 and unclipped[y // T, x // T] and a['lv'][y // T, x // T] >= 100]
    tabB = {tag: table(*H[tag], oriB, t) for tag in TAGS}
    k1, k5 = 0, list(BANDS).index('F3 0.23-0.30')
    thr1 = 0.1 * min(np.median(tabA[tag][0][:, k1]) for tag in TAGS)
    thr5 = 0.1 * min(np.median(tabA[tag][0][:, k5]) for tag in TAGS)
    keep = np.ones(len(oriB), bool)
    for tag in TAGS:
        keep &= (tabB[tag][0][:, k1] > thr1) & (tabB[tag][0][:, k5] > thr5)
    selB = {tag: (tabB[tag][0][keep], tabB[tag][1][keep]) for tag in TAGS}
    res['set_B'] = {'tile_px': t, 'candidates': len(oriB), 'tiles': int(keep.sum()), 'thresholds_contrast_power': [float(thr1), float(thr5)],
                    'long_over_dense': compare(selB[TAGS[0]], selB[TAGS[1]], tsec)}
    for tag in TAGS:
        r, lo, hi = pooled(*selB[tag])
        res['stacks'][tag]['set_B'] = {'snr_half_stack': r.tolist(), 'lo': lo.tolist(), 'hi': hi.tolist()}
        print('%s set B (%d tiles of 128 px of %d): half-stack signal-to-noise power  %s' % (tag, int(keep.sum()), len(oriB), '  '.join('%.1f' % v for v in r)))
    show('SET B: long over dense, %d tiles of 128 px' % int(keep.sum()), res['set_B']['long_over_dense'])
    # by tone (set B, the 1 s stack's level in master units)
    levB = tabB[TAGS[0]][2][keep]
    order = np.argsort(levB)
    third = max(1, len(order) // 3)
    for name, j in (('darkest_third', order[:third]), ('brightest_third', order[-third:])):
        c = compare((selB[TAGS[0]][0][j], selB[TAGS[0]][1][j]), (selB[TAGS[1]][0][j], selB[TAGS[1]][1][j]), tsec, n=200)
        res['set_B'][name] = {'tiles': int(len(j)), 'level_ratio_to_set_median': float(np.median(levB[j]) / np.median(levB)), 'long_over_dense': c}
        print('  set B %s (%d tiles, level %.2f of the median): signal-to-noise power %s' % (
            name, len(j), res['set_B'][name]['level_ratio_to_set_median'], '  '.join('%.3f' % v for v in c['signal_to_noise_power']['ratio'])))
    res['gate'] = gate(quiet=True)
    path = pathlib.Path(out)
    doc = json.loads(path.read_text()) if path.exists() else {}
    if 'arms' not in doc:
        doc = {'arms': {}}
    res['masters_sha256'] = {}
    for tag in TAGS:
        for par in ('even', 'odd'):
            name = 'ep%s-%s-%s' % (ARM, tag, par)
            log = (RIG / 'out' / name / 'log.txt').read_text(encoding='utf-8', errors='replace')
            res['masters_sha256'][name] = {'sha256': (RIG / 'out' / name / 'sha256.txt').read_text().split(),
                                           'env': re.search(r'env: (.*?) cli:', log).group(1),
                                           'folded': re.findall(r'folded +: (\d+ / \d+) frames', log)[-1]}
    doc['meta'] = {'engine': 'strehl 0.1.0-alpha.6 (3fa3a84c3c2b), C:/strehl-scratch/frontier/bin/strehl.exe',
                   'settings': 'rig/render.py (the desktop settings), STREHL_FRAME_PARITY=even|odd per half; fold only adds STREHL_OPTICAL_RESTORE=off',
                   'inputs': {tag: [r['folder'] for r in rows(tag)] for tag in TAGS},
                   'joined': 'each tag joined into one stack folder by hard links (enginepair.py merge); 16 renders in all',
                   'unit': 'green of two half-stack linear masters; signal = cross-spectrum, noise = auto - cross, over mean squared; ratios are long (3.2 s) over dense (1 s)'}
    doc['arms'][ARM.lstrip('-') or 'default'] = res
    path.write_text(json.dumps(doc, indent=1) + '\n')
    print('gate:', json.dumps(res['gate']))


def gate(quiet=False):
    """The pixel-shift gate per stack and per captured chunk, from the two half renders' logs (each log
    reports the groups of its own half; frame numbers count from 0 in the joined stack)."""
    out = {}
    for tag in TAGS:
        sizes = [len(r['positions']) for r in rows(tag)]
        edges = np.cumsum([0] + sizes)
        chunks = [{'planes': n, 'refused': 0, 'unmeasurable': 0, 'not_rebuilt': 0} for n in sizes]
        reasons, factors, frames, not_rebuilt, misreg = {}, [], set(), set(), []
        for par in ('even', 'odd'):
            log = RIG / 'out' / ('ep%s-%s-%s' % (ARM, tag, par)) / 'log.txt'
            if not log.exists():
                continue
            for line in log.read_text(encoding='utf-8', errors='replace').splitlines():
                m = re.search(r'frame (\d+) demoted to member 1: (.*)', line)
                if m and int(m.group(1)) not in frames:
                    i = int(m.group(1))
                    frames.add(i)
                    why = m.group(2)
                    mm = re.search(r'misregistered by ([0-9.]+) photosite', why)
                    if mm:
                        misreg.append(float(mm.group(1)))
                    why = re.sub(r'by [0-9.]+ (px|photosite)', r'by X \1', why)
                    why = re.sub(r' at p99.*', ' at p99', why)
                    why = re.sub(r'offsets \[.*?\] do', 'offsets do', why)
                    key = why.strip()[:110]
                    reasons[key] = reasons.get(key, 0) + 1
                    c = chunks[int(np.searchsorted(edges, i, side='right')) - 1]
                    c['refused'] += 1
                    c['unmeasurable'] += 'unmeasurable' in why
                m = re.search(r'frame (\d+) NOT assembled from measured positions', line)
                if m and int(m.group(1)) not in not_rebuilt:
                    not_rebuilt.add(int(m.group(1)))
                    chunks[int(np.searchsorted(edges, int(m.group(1)), side='right')) - 1]['not_rebuilt'] += 1
                m = re.search(r' assembled from measured positions.*?\(([0-9.]+) x an assembled plane\)', line)
                if m and 'NOT assembled' not in line:
                    factors.append(float(m.group(1)))
        out[tag] = {'planes': int(sum(sizes)), 'refused': len(frames), 'passed': int(sum(sizes)) - len(frames), 'reasons': reasons,
                    'misregistration_photosite_median': float(np.median(misreg)) if misreg else None,
                    'rebuilt': len(factors), 'not_rebuilt_folded_as_member_1': len(not_rebuilt),
                    'rebuilt_variance_factor_median': float(np.median(factors)) if factors else None,
                    'rebuilt_variance_factor_range': [min(factors), max(factors)] if factors else None,
                    'chunks': chunks}
        if not quiet:
            print(tag, json.dumps(out[tag]))
    return out


if __name__ == '__main__':
    op = sys.argv[1] if len(sys.argv) > 1 else ''
    if op == 'merge':
        merge(sys.argv[2])
    elif op == 'render':
        render(sys.argv[2], sys.argv[3:])
    elif op == 'measure':
        measure(sys.argv[2])
    elif op == 'gate':
        gate()
    else:
        raise SystemExit(__doc__)
