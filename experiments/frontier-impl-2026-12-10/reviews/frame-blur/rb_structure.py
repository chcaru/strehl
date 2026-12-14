"""Review of round 14: which of the owner's captures has the most one-directional fine structure?

  python rb_structure.py <codec exe> <out.json> <capture folder> [...]

Per capture (read only): member 1 of the base four-shot group at the middle plane (by the journal), restored into
this review's scratch, read with rawpy (`raw_image_visible` copied inside the context), deleted. On it, the lane's
own sector powers (`fb_measure.sec_tiles`: one green lattice, 256 px tiles, 0.15 to 0.45 cycles per lattice pixel,
four 45-degree sectors) and its witness rule (the 16 strongest tiles, none clipped). Structure anisotropy: the median
over those tiles of the strongest sector's power over the weakest's, and the strongest sector most often. A subject of
parallel ridges (wing veins, setae in rows, ruled scales) reads high.
"""
import json
import os
import pathlib
import subprocess
import sys
import tempfile

import numpy as np
import rawpy

HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1] / 'restore-gear'))
sys.path.insert(0, str(HERE.parents[2] / 'frame-blur' / 'scripts'))
sys.path.insert(0, str(HERE.parent))
os.environ['FB_HALF'] = '1'
import fb_measure  # noqa: E402  (the lane's measure, unchanged)
import rb_measure  # noqa: E402  (identity)

TMP = pathlib.Path('C:/strehl-scratch/impl/review-blur/tmp')
AX = ['x', '45', 'y', '135']
codec, outp = sys.argv[1], pathlib.Path(sys.argv[2])
TMP.mkdir(parents=True, exist_ok=True)
out = []
for folder in map(pathlib.Path, sys.argv[3:]):
    ident = rb_measure.identity(folder)
    base = {k: v for k, v in ident.items() if v['tier'] == 'base' and v['members'] == 4 and (folder / k).exists()}
    if not base:
        out.append(dict(folder=folder.name, note='no four-shot base group'))
        continue
    ords = sorted({v['ordinal'] for v in base.values()})
    mid = ords[len(ords) // 2]
    name = sorted(k for k, v in base.items() if v['ordinal'] == mid and v['member'] == 1)[0]
    with tempfile.TemporaryDirectory(dir=str(TMP)) as td:
        r = subprocess.run([codec, 'restore', str(folder / name), '--output-dir', td], capture_output=True, text=True)
        if r.returncode != 0:
            out.append(dict(folder=folder.name, note='restore failed'))
            continue
        arw = next(pathlib.Path(td).glob('*.ARW'))
        m = fb_measure.measure(arw)
        arw.unlink()
    P = np.array(m['sec'])
    clip = np.array(m['clip'])
    tot = P.sum(1)
    ok = np.where(clip <= 0)[0]
    floor = np.percentile(tot, 20)
    idx = ok[np.argsort(-tot[ok])][:16]
    idx = idx[tot[idx] >= 4 * floor]
    if len(idx) < 4:
        out.append(dict(folder=folder.name, note='under 4 witness tiles'))
        continue
    ratio = P[idx].max(1) / np.maximum(P[idx].min(1), 1e-30)
    dom = np.bincount(P[idx].argmax(1), minlength=4)
    out.append(dict(folder=folder.name, plane=mid, frame=name, tiles=int(len(idx)),
                    anisotropy=float(np.median(ratio)), dominant=AX[int(dom.argmax())],
                    dominant_share=float(dom.max() / len(idx))))
    print(json.dumps(out[-1]), flush=True)
outp.write_text(json.dumps(out, indent=1))
