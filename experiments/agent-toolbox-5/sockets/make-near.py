"""make-near.py <folder of a processor fold with --winner> <out folder> [reach] [shift]
Writes one rule, "near", as near.wgsl, near.rs and near-hull.wgsl: at the two finest sizes a plane
further than `reach` planes from the leading one has no vote. The leading plane is read off the fold
itself, at size 6 (64 px), and stands in the patch as a small table. `shift` moves it (the placebo)."""
import json, pathlib, sys
import numpy as np
from scipy import ndimage as ni
src, out = map(pathlib.Path, sys.argv[1:3])
reach, shift = (int(v) for v in (sys.argv[3:5] + ['4', '0'][len(sys.argv[3:5]):]))
doc = json.loads((src / 'fold.json').read_text()); K = 5
gw, gh = doc['levels'][K]
won = np.fromfile(src / f'winner-{K}.i32', '<i4').reshape(gh, gw)
idx = ni.distance_transform_edt(won < 0, return_distances=False, return_indices=True)
near = ni.median_filter(won[tuple(idx)], 3, mode='nearest')
near = np.clip(near + shift, 0, 255).astype(np.uint8)
flat = np.pad(near.ravel(), (0, -near.size % 4)); words = flat.view('<u4')
rows = lambda s: ',\n    '.join(', '.join(f'0x{w:08x}{s}' for w in words[i:i + 8]) for i in range(0, len(words), 8))
here = pathlib.Path(__file__).parent; out.mkdir(parents=True, exist_ok=True)
for name in ('near.wgsl', 'near-hull.wgsl', 'near.rs'):
    t = (here / 'patches' / f'{name}.in').read_text()
    t = (t.replace('@WORDS@', rows('u' if 'wgsl' in name else '')).replace('@N@', str(len(words)))
          .replace('@GW@', str(gw)).replace('@GH@', str(gh)).replace('@REACH@', f'{reach}.0'))
    (out / name).write_text(t, newline='\n')
print(f'near: {gw}x{gh}, planes {near.min()} to {near.max()}, {len(words)} words')
