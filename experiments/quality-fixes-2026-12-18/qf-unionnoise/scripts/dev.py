"""qf-unionnoise: finished full-size HDR pictures of several masters with one recipe, brought to one light.

    python -B dev.py <reference lum.npy> <tag> [<tag> ...]          work root: C:/strehl-scratch/impl/qf-unionnoise

For each runs/<tag>/master.tiff: the finish lane's union recipe (key in the recipe), its exposure moved by the gain that brings
the master to the light of the reference (noise.gain on lum/<tag>.npy); `develop` of candidate 23 with the owner's HDR preset;
the result's luminance in lum/<tag>-hdr.npy. The recipe's Adaptive field is the same in all, laid over the same frame."""
import json
import math
import pathlib
import subprocess
import sys

import numpy as np

sys.dont_write_bytecode = True
import noise

ROOT = pathlib.Path('C:/strehl-scratch/impl/qf-unionnoise')
EXE = 'C:/strehl-scratch/impl/integration/c23/package/strehl-cli.exe'
PRESETS = 'C:/strehl-scratch/impl/qf-javanicafinish/owner/export-presets.json'
ref = np.load(sys.argv[1])
for tag in sys.argv[2:]:
    tag, _, via = tag.partition('@')                       # b@a: b is brought to a's light, and a's own gain to the reference is used
    out = ROOT / 'runs' / tag
    v = np.load(ROOT / 'lum' / (tag + '.npy'))
    g = noise.gain(ref, v)
    if via:
        w = np.load(ROOT / 'lum' / (via + '.npy'))
        g = noise.gain(ref, w) * noise.gain(w, v)
    r = json.load(open(ROOT / 'work' / 'recipe-base.json'))
    r['global']['exposure'] = 0.5 + math.log2(g)
    rec = out / 'recipe.json'
    rec.write_text(json.dumps(r), encoding='utf-8')
    avif = out / 'hdr.avif'
    cmd = [EXE, 'develop', str(out / 'master.tiff'), '--recipe', str(rec), '--without-side-files', '--out', str(avif),
           '--export-presets', PRESETS, '--preset', 'HDR']
    print(tag, 'gain %.4f exposure %.4f' % (g, r['global']['exposure']), ' '.join(cmd), flush=True)
    p = subprocess.run(cmd, capture_output=True, text=True, env={**__import__('os').environ, 'LOCALAPPDATA': str(ROOT / 'local')})
    print(p.stdout[-600:], p.stderr[-900:], 'exit', p.returncode, flush=True)
    if p.returncode:
        sys.exit(p.returncode)
    np.save(ROOT / 'lum' / (tag + '-hdr.npy'), noise.lum(str(avif)))
