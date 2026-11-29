"""Q26: where the demoted planes are in focus, what folding their members changed.

  python demoted-tiles.py --harness DIR --base DIR --out results.json

DIR holds a `scripts/second-subject.py --keep` run (gpu-default*, gpu-switch* masters and
logs); --base holds `gpu-base-master.tiff`, `gpu-base.tiff` and `gpu-base.depth.{tif,json}`
from the build before the change (render-one.py, STREHL_DEPTH_MAP=on).

1. Default path: the new build's default full render against the old build's, pixel for
   pixel (linear master and sRGB TIFF), and the file bytes.
2. Where the switch changed the picture: the fraction of output pixels that differ, and
   for the depth cells holding a changed pixel, the distance of their focus index (the
   depth map, fractional index into the stack's frames) to the nearest demoted plane,
   against the same distance over every cell.
3. The harness's half-stack instrument (its own `halves`, 256 px tiles, five bands)
   restricted to the tiles whose median in-focus index lies within 1 plane of a demoted
   plane ("demoted tiles"), and, as the null, to tiles at least 6 planes from any
   ("far tiles"): median switch/default of N, and of S where S > N in both arms.
"""
import argparse
import hashlib
import importlib.util
import json
import pathlib
import re

import numpy as np
import tifffile

HERE = pathlib.Path(__file__).resolve()
HARNESS = HERE.parents[2] / 'scripts' / 'second-subject.py'
spec = importlib.util.spec_from_file_location('second_subject', HARNESS)
ss = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ss)
T = ss.T
CELL = 16  # output px per depth cell (8 plane px, 2 output px per plane px)


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''):
            h.update(b)
    return h.hexdigest()


def demoted_planes(log):
    text = pathlib.Path(log).read_text(errors='replace')
    return sorted({int(m) for m in re.findall(r'frame (\d+) demoted to member 1', text)})


def fold_reports(log):
    text = pathlib.Path(log).read_text(errors='replace')
    out = {}
    for m in re.finditer(r'frame (\d+) demoted; its members folded .*?: (.*); ([0-9.]+) samples a site', text):
        out[int(m.group(1))] = {'members': m.group(2), 'samples_per_site': float(m.group(3))}
    return out


def identity(harness, base):
    rows = {}
    for kind, a, b in (('linear master', harness / 'gpu-default-master.tiff', base / 'gpu-base-master.tiff'),
                       ('sRGB TIFF', harness / 'gpu-default.tiff', base / 'gpu-base.tiff')):
        x, y = tifffile.imread(a), tifffile.imread(b)
        same = x.shape == y.shape and x.dtype == y.dtype and np.array_equal(x.view(np.uint8), y.view(np.uint8))
        rows[kind] = {'new_build': str(a), 'old_build': str(b), 'shape': list(x.shape), 'dtype': str(x.dtype),
                      'pixels_bit_identical': bool(same),
                      'differing_samples': int(np.count_nonzero(x != y)) if x.shape == y.shape else None,
                      'file_sha256_new': sha(a), 'file_sha256_old': sha(b)}
        if not rows[kind]['pixels_bit_identical'] or rows[kind]['file_sha256_new'] != rows[kind]['file_sha256_old']:
            with tifffile.TiffFile(a) as ta, tifffile.TiffFile(b) as tb:
                diff = {}
                for tag in ta.pages[0].tags.values():
                    other = tb.pages[0].tags.get(tag.code)
                    if other is None or (tag.value != other.value and not isinstance(tag.value, (tuple, list))):
                        diff[tag.name] = [str(tag.value)[:120], str(other.value)[:120] if other else None]
                rows[kind]['tags_that_differ'] = diff
    return rows


def where_changed(harness, focus, valid, demoted):
    a = tifffile.imread(harness / 'gpu-default-master.tiff')
    b = tifffile.imread(harness / 'gpu-switch-master.tiff')
    changed = np.any(a != b, axis=-1)
    h, w = changed.shape
    ch, cw = focus.shape
    cells = changed[:ch * CELL, :cw * CELL].reshape(ch, CELL, cw, CELL).any(axis=(1, 3))
    dist = np.min(np.abs(focus[..., None] - np.array(demoted, dtype=np.float32)[None, None, :]), axis=-1)
    hist = lambda m: np.histogram(dist[m], bins=[0, 1, 2, 4, 8, 16, 1e9])[0].tolist()  # noqa: E731
    return {'changed_pixels_fraction': float(changed.mean()),
            'cells_with_a_change': int(cells.sum()), 'cells': int(cells.size),
            'distance_bins_planes': [0, 1, 2, 4, 8, 16, 'inf'],
            'changed_cells_by_distance_to_a_demoted_plane': hist(cells & valid),
            'all_cells_by_distance': hist(valid),
            'max_abs_change_linear': float(np.max(np.abs(a - b)))}


def tile_focus(focus, valid, h, w):
    out = []
    for y in range(0, h - T + 1, T):
        for x in range(0, w - T + 1, T):
            f = focus[y // CELL:(y + T) // CELL, x // CELL:(x + T) // CELL]
            v = valid[y // CELL:(y + T) // CELL, x // CELL:(x + T) // CELL]
            out.append(float(np.median(f[v])) if v.mean() >= 0.5 else np.nan)
    return np.array(out)


def restricted(a, b, select):
    na, nb = np.array([t[3] for t in a]), np.array([t[3] for t in b])
    sa, sb = np.array([t[2] for t in a]) - na, np.array([t[2] for t in b]) - nb
    bands = []
    for i, (lo, hi) in enumerate(ss.BANDS):
        ok = select & (na[:, i] > 0) & (nb[:, i] > 0)
        sig = ok & (sa[:, i] > na[:, i]) & (sb[:, i] > nb[:, i])
        bands.append({'cycles_per_px': [lo, hi], 'tiles': int(ok.sum()),
                      'noise_switch_over_default': float(np.median(nb[ok, i] / na[ok, i])) if ok.any() else None,
                      'noise_p10_p90': ([float(np.percentile(nb[ok, i] / na[ok, i], 10)),
                                         float(np.percentile(nb[ok, i] / na[ok, i], 90))] if ok.any() else None),
                      'signal_switch_over_default': float(np.median(sb[sig, i] / sa[sig, i])) if sig.sum() >= 5 else None,
                      'tiles_with_signal': int(sig.sum()),
                      'SN_default': float(np.median(sa[ok, i] / na[ok, i])) if ok.any() else None,
                      'SN_switch': float(np.median(sb[ok, i] / nb[ok, i])) if ok.any() else None})
    return bands


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--harness', type=pathlib.Path, required=True)
    ap.add_argument('--base', type=pathlib.Path, required=True)
    ap.add_argument('--out', type=pathlib.Path, required=True)
    a = ap.parse_args()
    demoted = demoted_planes(a.harness / 'gpu-switch.log')
    with tifffile.TiffFile(a.base / 'gpu-base.depth.tif') as t:
        focus, contrast = t.pages[0].asarray(), t.pages[1].asarray()
    valid = np.isfinite(focus) & (contrast > 0)
    report = {'demoted_planes': demoted,
              'fold_reports_full_render': fold_reports(a.harness / 'gpu-switch.log'),
              'default_path_identity': identity(a.harness, a.base),
              'where_the_switch_changed_the_picture': where_changed(a.harness, focus, valid, demoted)}
    h, w = tifffile.imread(a.harness / 'gpu-default-master.tiff').shape[:2]
    tf = tile_focus(focus, valid, h, w)
    dist = np.array([np.min(np.abs(f - np.array(demoted))) if np.isfinite(f) else np.inf for f in tf])
    near, far = dist <= 1.0, (dist >= 6.0) & np.isfinite(dist)
    report['tiles'] = {'demoted_tiles': int(near.sum()), 'far_tiles': int(far.sum()), 'all': len(tf),
                       'demoted_tile_planes': sorted({int(round(f)) for f in tf[near]})}
    for name, ch in (('red', 0), ('green', 1), ('blue', 2)):
        da, db = ss.halves(a.harness, 'gpu-default', ch), ss.halves(a.harness, 'gpu-switch', ch)
        report.setdefault('demoted_tiles', {})[name] = restricted(da, db, near)
        report.setdefault('far_tiles_null', {})[name] = restricted(da, db, far)
    a.out.write_text(json.dumps(report, indent=1))
    print(json.dumps(report, indent=1))


if __name__ == '__main__':
    main()
