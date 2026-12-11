"""Sanity numbers for one capture folder of the day session: per frame, the whole-frame mean of the CFA
(raws.load removes black) and the green mean; for a series, each frame over the series median, the rms, the
largest neighbour step and the clipped share.

    python lvl.py <capture folder> [every N]    (every N: read only every Nth frame)
"""
import json
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
DRV = HERE.parent.parent / 'frontier-2026-12-10' / 'rig'
sys.path.insert(0, str(DRV))
import measure as M  # noqa: E402

BLACK = 0.0  # raws.load returns black-subtracted CFA


def main():
    folder = pathlib.Path(sys.argv[1])
    every = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    names = sorted(p.name[:-len('.straw')] for p in folder.glob('frame-*.ARW.straw'))
    rows = []
    for name in names[::every]:
        d = M.load(str(folder), name)
        cfa = d['cfa'].astype(np.float32)
        g = 0.5 * (cfa[0::2, 1::2].mean() + cfa[1::2, 0::2].mean()) - BLACK
        rows.append({'name': name, 'mean': float(cfa.mean() - BLACK), 'g': float(g),
                     'clip': float(d['clip'].mean()), 'p999': float(np.percentile(cfa, 99.9) - BLACK)})
    m = np.array([r['mean'] for r in rows])
    rel = m / np.median(m)
    step = np.abs(np.diff(rel)) if len(rel) > 1 else np.zeros(1)
    out = {'folder': str(folder), 'frames_on_disk': len(names), 'frames_read': len(rows),
           'mean_median_dn': float(np.median(m)), 'rel_min': float(rel.min()), 'rel_max': float(rel.max()),
           'rel_rms_pct': float(100 * rel.std()), 'neighbour_step_rms_pct': float(100 * np.sqrt((step ** 2).mean())),
           'neighbour_step_max_pct': float(100 * step.max()),
           'trend_pct_per_frame': float(100 * np.polyfit(np.arange(len(rel)), rel, 1)[0]) if len(rel) > 2 else None,
           'clip_max': max(r['clip'] for r in rows), 'p999_max_dn': max(r['p999'] for r in rows),
           'frames': rows}
    print(json.dumps({k: v for k, v in out.items() if k != 'frames'}))
    (pathlib.Path('C:/strehl-scratch/impl/rig/lvl') / (folder.name + '.json')).parent.mkdir(parents=True, exist_ok=True)
    (pathlib.Path('C:/strehl-scratch/impl/rig/lvl') / (folder.name + '.json')).write_text(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
