"""Whole renders of the made stacks (kept by tests/pits-whole.rs under PITS_WHOLE_KEEP=1): with the switch unset, the same bytes as an older program's, on the processor and on the card; the same with `long` (an older program that has it); then each new arm (ARMS), and how far the card's light is from the processor's.
    python -B madebytes.py <old program> <new program> <folder of a made stack> ...
MADE_ARMS: only these arms, `unset` first, `|` between. MADE_AGAINST: those that must be the older program's."""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard
memguard.limit(2.5)
import hashlib
import os
import pathlib
import subprocess
import sys
import tempfile

import numpy as np

old, new, *stacks = sys.argv[1:]
LONG, COLOUR, ONE = {'STREHL_HIGHLIGHT_EDGE': 'long'}, {'STREHL_HIGHLIGHT_EDGE': 'colour'}, {'STREHL_PYRAMID_ONE_EXPOSURE': 'on'}
ARMS = {'unset': {}, 'long': LONG, 'colour': COLOUR, 'one exposure': ONE, 'colour and one exposure': COLOUR | ONE, 'untied': {'STREHL_PYRAMID_ONE_EXPOSURE': 'untied'}, 'colour and untied': COLOUR | {'STREHL_PYRAMID_ONE_EXPOSURE': 'untied'}}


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
        return [hashlib.sha256(b).hexdigest()[:16] for b in both], tifffile.imread(d + '/master.tiff').astype(np.float64), card[:1], tifffile.imread(d + '/photo.tiff')


if os.environ.get('MADE_ARMS'):
    ARMS = {a: ARMS[a] for a in os.environ['MADE_ARMS'].split('|')}
AGAINST = (os.environ.get('MADE_AGAINST') or 'unset|long|one exposure|colour and one exposure').split('|')
bad = 0
for stack in map(pathlib.Path, stacks):
    light = {}
    for fold in ('off', 'auto'):
        for arm, switches in ARMS.items():
            b = render(new, stack, fold, switches)
            light[fold, arm] = b[1]
            words = 'differs from unset at %d values' % (b[1] != light[fold, 'unset']).sum()
            if arm in AGAINST:
                a = render(old, stack, fold, switches)
                apart = (a[1] != b[1]).sum(), (a[3] != b[3]).sum()
                bad += any(apart)
                words += '; the older program\'s bytes: ' + ('EQUAL' if a[0] == b[0] else 'DIFFERENT') + '; values that differ, the light %d, the picture %d' % apart
            print(stack.name, 'fold', fold, arm, *b[0], words, b[2], flush=True)
    for arm in ARMS:
        d = abs(light['off', arm] - light['auto', arm])
        print(stack.name, 'card against processor, %s: %d of %d values differ, most %g of a top of %g' % (arm, (d > 0).sum(), d.size, d.max(), light['off', arm].max()), flush=True)
sys.exit(bad)
