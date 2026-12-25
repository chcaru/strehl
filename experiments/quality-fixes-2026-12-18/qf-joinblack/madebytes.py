"""Whole renders of the made stacks (kept by tests/pits-whole.rs under PITS_WHOLE_KEEP=1): with the switch unset, the same bytes as an older program's, on the processor and on the card; with it on, how far the card's light is from the processor's.
    python -B madebytes.py <old program> <new program> <folder of a made stack> ..."""
import hashlib
import os
import pathlib
import subprocess
import sys
import tempfile

import numpy as np

old, new, *stacks = sys.argv[1:]
LONG = {'STREHL_HIGHLIGHT_EDGE': 'long'}


def render(program, stack, fold, switches={}):
    with tempfile.TemporaryDirectory() as d:
        env = {k: v for k, v in os.environ.items() if not k.startswith('STREHL_')} | switches
        env |= {'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_GPU_FOLD': fold, 'LOCALAPPDATA': d, 'STREHL_CACHE_DIR': d + '/cache', 'STREHL_WARPMAP': str(stack / 'map.txt')}
        done = subprocess.run([program, 'stack', str(stack / 'made'), '--merge', 'pyramid', '--srgb', '--out', d + '/photo.tiff', '--linear-master', d + '/master.tiff'], env=env, capture_output=True)
        said = done.stderr.decode('utf-8', 'replace')
        if done.returncode and 'GPU upload buffer was not re-mapped' in said:     # main's own fault, about one short render in fifteen (qf-joinblack.md)
            print('   (stopped by the upload buffer; once more)', pathlib.Path(program).name, flush=True)
            return render(program, stack, fold, switches)
        assert done.returncode == 0, said[-2000:]
        card = [x for x in said.splitlines() if 'GPU' in x or 'device' in x]
        build = subprocess.run([program, '--version'], capture_output=True, text=True).stdout.split('(')[1].split(')')[0].encode()
        both = [pathlib.Path(d, n).read_bytes() for n in ('photo.tiff', 'master.tiff')]
        both[0] = both[0].replace(build, b'')                                      # the picture carries the program's own name
        import tifffile
        return [hashlib.sha256(b).hexdigest()[:16] for b in both], tifffile.imread(d + '/master.tiff').astype(np.float64), card[:1]


bad = 0
for stack in map(pathlib.Path, stacks):
    light = {}
    for fold in ('off', 'auto'):
        a, b = render(old, stack, fold), render(new, stack, fold)
        on = render(new, stack, fold, LONG)
        light[fold] = b[1], on[1]
        bad += a[0] != b[0]
        print(stack.name, 'fold', fold, 'switch unset', 'EQUAL' if a[0] == b[0] else 'DIFFERENT', *a[0], '| on:', 'the same' if on[0] == b[0] else 'differs at %d values' % (on[1] != b[1]).sum(), on[2], flush=True)
    for k, word in enumerate(('unset', 'on')):
        d = abs(light['off'][k] - light['auto'][k])
        print(stack.name, 'card against processor, switch %s: %d of %d values differ, most %g of a top of %g' % (word, (d > 0).sum(), d.size, d.max(), light['off'][k].max()), flush=True)
sys.exit(bad)
