"""Session 2's measurement: the lamp's level per member and per group, in fixed regions of the RAW.

    python -I analyse.py ROWS.jsonl CAPS_DIR OUT.json [LAMP_LIT_UNIX]

The line, stated before looking: the plan's 2 % between members of a group or between groups (planes).

Regions (the rule fixed before any session 2 value was read; revised once on a session 1 frame, where the
first rule found no flat lit block on the black ground): the first good group's first member is cut into
256 x 256 photosite blocks on an even grid, inside the decoded active area (`raw_image_visible`) less a
128-photosite margin. Blocks with any photosite at or above 90 % of the clip (16383 - 64) are dropped.
- FLAT: among the brightest tenth of blocks (by mean over black), the one with the lowest std over mean.
- BRIGHT: the block with the highest mean.
- LIT: every block in the brightest quarter, pooled (the four-shot photosite shift averages out).
- WHOLE: the whole active area less the margin (the lamp check's measure, all four CFA sites pooled).
The same blocks are used for every frame. Each RAW is restored from its .straw by this lane's own build of
strehl-raw-archive into a temporary folder, decoded with rawpy (copied inside the context), then deleted.
Four-shot members move the sensor by one photosite: a region's mean carries that sampling shift too, most in
the bright region (structure), least in the flat one, which is the headline.
"""
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile

import numpy as np
import rawpy

ARCHIVE = pathlib.Path('C:/strehl-scratch/impl/wt/qf-rigsessions/target/release/strehl-raw-archive.exe')
PIN = 16383
BLOCK, MARGIN = 256, 128


def decode(straw):
    tmp = pathlib.Path(tempfile.mkdtemp(prefix='s2a-', dir='C:/strehl-scratch/impl/qf-rigsessions/s2'))
    try:
        subprocess.run([str(ARCHIVE), 'restore', str(straw), '--output-dir', str(tmp)], check=True, capture_output=True)
        arw = tmp / straw.name[:-len('.straw')]
        with rawpy.imread(str(arw)) as raw:
            img = raw.raw_image_visible.copy()
            black = np.array(raw.black_level_per_channel, dtype=np.float32)
            pattern = raw.raw_pattern.copy()
        return img, black, pattern
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def over_black(img, black, pattern):
    cfa = img.astype(np.float32)
    for y in (0, 1):
        for x in (0, 1):
            cfa[y::2, x::2] -= black[pattern[y, x]]
    return cfa


def pick_regions(img, cfa):
    h, w = img.shape
    blacks = img.astype(np.float32) - cfa
    top_over_black = PIN - float(np.median(blacks))
    clip = PIN - 64
    blocks = []
    for y in range(MARGIN, h - MARGIN - BLOCK + 1, BLOCK):
        for x in range(MARGIN, w - MARGIN - BLOCK + 1, BLOCK):
            raw_b = img[y:y + BLOCK, x:x + BLOCK]
            if raw_b.max() >= 0.9 * clip:
                continue
            b = cfa[y:y + BLOCK, x:x + BLOCK]
            m = float(b.mean())
            blocks.append((m, float(b.std() / max(m, 1e-6)), y, x))
    ms = np.array([b[0] for b in blocks])
    top10 = [b for b in blocks if b[0] >= np.percentile(ms, 90)]
    top25 = [b for b in blocks if b[0] >= np.percentile(ms, 75)]
    flat = min(top10, key=lambda b: b[1])
    bright = max(blocks, key=lambda b: b[0])
    return {'flat': [flat[2], flat[3], BLOCK, BLOCK], 'flat_cv': flat[1], 'flat_mean': flat[0],
            'bright': [bright[2], bright[3], BLOCK, BLOCK], 'bright_mean': bright[0],
            'lit': [[b[2], b[3], BLOCK, BLOCK] for b in top25], 'lit_blocks': len(top25),
            'whole': [MARGIN, MARGIN, h - 2 * MARGIN, w - 2 * MARGIN], 'top_over_black': top_over_black}


def level(cfa, img, r):
    if r and isinstance(r[0], list):
        return float(np.mean([cfa[y:y + hh, x:x + ww].mean() for y, x, hh, ww in r]))
    y, x, hh, ww = r
    return float(cfa[y:y + hh, x:x + ww].mean())


def main():
    rows = [json.loads(x) for x in open(sys.argv[1]) if x.strip()]
    caps = pathlib.Path(sys.argv[2])
    out = pathlib.Path(sys.argv[3])
    lit = float(sys.argv[4]) if len(sys.argv) > 4 else None
    good = [r for r in rows if r.get('folder') and 'error' not in r]
    regions = None
    groups = []
    for r in good:
        folder = caps / pathlib.Path(r['folder']).name
        if not folder.exists():
            folder = pathlib.Path(r['folder'].replace('\\\\?\\', ''))
        straws = sorted(folder.glob('frame-*.straw'))
        members = []
        for s in straws:
            img, black, pattern = decode(s)
            cfa = over_black(img, black, pattern)
            if regions is None:
                regions = pick_regions(img, cfa)
            members.append({'file': s.name, 'clip_frac': float((img >= PIN - 64).mean()),
                            **{k: level(cfa, img, regions[k]) for k in ('flat', 'bright', 'lit', 'whole')}})
        t = (r['unix_start'] + r.get('unix_end', r['unix_start'])) / 2
        groups.append({'i': len(groups), 'folder': folder.name, 'unix': t, 'since_lit_s': (t - lit) if lit else None,
                       'w_before': r.get('w_before'), 'w_after': r.get('w_after'), 'members': members})
        print(len(groups), folder.name, len(members), round(members[0]['flat'], 2) if members else None, flush=True)
    res = {'regions': regions, 'line': 0.02, 'groups': groups}
    for k in ('flat', 'bright', 'lit', 'whole'):
        gm = np.array([np.mean([m[k] for m in g['members']]) for g in groups])
        within = [(max(m[k] for m in g['members']) - min(m[k] for m in g['members'])) / np.mean([m[k] for m in g['members']])
                  for g in groups]
        steps = np.abs(np.diff(gm)) / gm[:-1] if len(gm) > 1 else np.array([])
        res[k] = {'group_mean_first': float(gm[0]), 'group_mean_last': float(gm[-1]),
                  'total_change': float(gm[-1] / gm[0] - 1), 'range_over_series': float((gm.max() - gm.min()) / np.median(gm)),
                  'within_group_range_max': float(max(within)), 'within_group_range_median': float(np.median(within)),
                  'between_groups_step_max': float(steps.max()) if len(steps) else None,
                  'between_groups_step_median': float(np.median(steps)) if len(steps) else None,
                  'over_line_within': int(sum(1 for v in within if v > 0.02)),
                  'over_line_between': int(sum(1 for v in steps if v > 0.02))}
        if lit and len(gm) >= 6:
            try:
                from scipy.optimize import curve_fit
                tt = np.array([g['since_lit_s'] for g in groups])
                f = lambda t, a, b, tau: a + b * np.exp(-t / tau)  # noqa: E731
                p, _ = curve_fit(f, tt, gm, p0=[gm[-1], gm[0] - gm[-1], 600], maxfev=20000)
                res[k]['fit'] = {'final': float(p[0]), 'amplitude_frac': float(p[1] / p[0]), 'tau_s': float(p[2]),
                                 'resid_rms_frac': float(np.std(gm - f(tt, *p)) / p[0])}
            except Exception as e:  # noqa: BLE001
                res[k]['fit'] = {'error': repr(e)[:200]}
        w = np.array([np.nanmean([g['w_before'] or np.nan, g['w_after'] or np.nan]) for g in groups], dtype=float)
        ok = np.isfinite(w)
        if ok.sum() > 3:
            res[k]['corr_with_watts'] = float(np.corrcoef(w[ok], gm[ok])[0, 1])
            res[k]['watts_range'] = [float(np.nanmin(w)), float(np.nanmax(w))]
    out.write_text(json.dumps(res, indent=1))
    print(json.dumps({k: res[k] for k in ('flat', 'bright', 'lit', 'whole')}, indent=1))
    print(json.dumps({k: v for k, v in res['regions'].items() if k != 'lit'}))


if __name__ == '__main__':
    main()
