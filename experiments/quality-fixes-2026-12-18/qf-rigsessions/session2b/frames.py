"""Session 2B item 4, from session 2's kept frames (no new capture): the light's two levels per colour channel,
and whether a frame caught a step in the middle of its 1 s exposure.

    python -I frames.py ANALYSIS.json CAPS_DIR OUT.json

Regions: session 2's pooled lit blocks (analysis JSON `regions.lit`). For each frame:
- per CFA channel (R, G1, G2, B, from rawpy's pattern and colour description), the mean over black in the
  lit blocks;
- per horizontal band (16 bands of the active area), the mean over the lit blocks in that band, divided by
  the same for a reference frame (the first member of the warm series' second group, bright). The camera
  shoots with its electronic shutter, which reads rows in turn: a level step during a frame's exposure or
  readout leaves the band ratios sloped, top to bottom. The span (largest less smallest band ratio, over
  their mean) is reported per frame; bands with fewer than 3 lit blocks are left out.
"""
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'session2'))
import importlib.util  # noqa: E402

spec = importlib.util.spec_from_file_location('a', str(pathlib.Path(__file__).resolve().parents[1] / 'session2' / 'analyse.py'))
A = importlib.util.module_from_spec(spec)
spec.loader.exec_module(A)
import rawpy  # noqa: E402

BANDS = 16


def channels(straw):
    import shutil
    import subprocess
    import tempfile
    tmp = pathlib.Path(tempfile.mkdtemp(prefix='s2b-', dir='C:/strehl-scratch/impl/qf-rigsessions/s2b'))
    try:
        subprocess.run([str(A.ARCHIVE), 'restore', str(straw), '--output-dir', str(tmp)], check=True, capture_output=True)
        arw = tmp / straw.name[:-len('.straw')]
        with rawpy.imread(str(arw)) as raw:
            img = raw.raw_image_visible.copy()
            black = np.array(raw.black_level_per_channel, dtype=np.float32)
            pattern = raw.raw_pattern.copy()
            colours = raw.color_desc.decode()
        return A.over_black(img, black, pattern), pattern, colours
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def measure(cfa, pattern, colours, lit, h):
    names, g = {}, 0
    for y in (0, 1):
        for x in (0, 1):
            c = colours[pattern[y, x]]
            if c == 'G':
                g += 1
                c = 'G%d' % g
            names[(y, x)] = c
    ch = {}
    for (yy, xx), c in names.items():
        ch[c] = float(np.mean([cfa[y + yy:y + hh:2, x + xx:x + ww:2].mean() for y, x, hh, ww in lit]))
    band_h = h / BANDS
    bands = []
    for b in range(BANDS):
        blocks = [r for r in lit if b * band_h <= r[0] + r[2] / 2 < (b + 1) * band_h]
        bands.append(float(np.mean([cfa[y:y + hh, x:x + ww].mean() for y, x, hh, ww in blocks])) if len(blocks) >= 3 else None)
    return ch, bands


def main():
    an = json.load(open(sys.argv[1]))
    caps = pathlib.Path(sys.argv[2])
    lit = an['regions']['lit']
    frames = []
    for gi, g in enumerate(an['groups']):
        folder = caps / g['folder']
        for m in g['members']:
            cfa, pattern, colours = channels(folder / m['file'])
            ch, bands = measure(cfa, pattern, colours, lit, cfa.shape[0])
            frames.append({'group': gi, 'file': m['file'], 'since_lit_s': g['since_lit_s'], 'lit': m['lit'],
                           'ch': ch, 'bands': bands})
            print(gi, m['file'], round(m['lit'], 1), flush=True)
    ref = frames[4]['bands']          # group 1, member 1 (bright)
    med = float(np.median([f['lit'] for f in frames]))
    for f in frames:
        r = [b / rb for b, rb in zip(f['bands'], ref) if b is not None and rb is not None]
        f['band_ratio'] = r
        f['band_span'] = float((max(r) - min(r)) / np.mean(r))
        f['band_slope'] = float(np.polyfit(np.arange(len(r)), np.array(r) / np.mean(r), 1)[0] * (len(r) - 1))
        f['level'] = f['lit'] / med
    bright = [f for f in frames if f['level'] >= 1.05]
    dim = [f for f in frames if f['level'] <= 0.97]
    res = {'n_frames': len(frames), 'bright': len(bright), 'dim': len(dim)}
    res['ratio_bright_over_dim'] = {c: float(np.mean([f['ch'][c] for f in bright]) / np.mean([f['ch'][c] for f in dim]))
                                    for c in frames[0]['ch']}
    # the cleanest pair: within one group, members on either side of a step (same moment, same framing)
    pairs = []
    for gi in sorted(set(f['group'] for f in frames)):
        fs = [f for f in frames if f['group'] == gi]
        hi = [f for f in fs if f['level'] >= 1.05]
        lo = [f for f in fs if f['level'] <= 0.97]
        if hi and lo:
            pairs.append({'group': gi, 'since_lit_s': fs[0]['since_lit_s'],
                          'ratio': {c: float(np.mean([f['ch'][c] for f in hi]) / np.mean([f['ch'][c] for f in lo]))
                                    for c in fs[0]['ch']}})
    res['within_group_pairs'] = pairs
    spans = sorted(((f['band_span'], f['band_slope'], f['group'], f['file'], round(f['level'], 3)) for f in frames),
                   reverse=True)
    res['band_span_median'] = float(np.median([s[0] for s in spans]))
    res['band_span_top'] = spans[:8]
    res['frames'] = [{k: f[k] for k in ('group', 'file', 'since_lit_s', 'level', 'ch', 'band_span', 'band_slope')}
                     for f in frames]
    pathlib.Path(sys.argv[3]).write_text(json.dumps(res, indent=1))
    print(json.dumps({k: res[k] for k in ('n_frames', 'bright', 'dim', 'ratio_bright_over_dim', 'within_group_pairs',
                                          'band_span_median', 'band_span_top')}, indent=1))


if __name__ == '__main__':
    main()
