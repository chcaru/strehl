"""Whole renders of the made stacks by two programs, the switch unset: the same files, byte for byte? One job of hold.py's.
    python -B madebytes.py <old program> <new program> <folder of a made stack> ...      (kept by tests/pits-whole.rs under PITS_WHOLE_KEEP=1)
Each stack three ways: no experiment at all on the processor, the chosen pictures' three switches on the processor, the same on the card. And once more with the form, which must differ; and with it by a recipe, whose file beside the master must carry the marks."""
import hashlib
import os
import pathlib
import subprocess
import sys
import tempfile
import tomllib

old, new, *stacks = sys.argv[1:]
FOUR = {'STREHL_PIXEL_SHIFT': 'remosaic'}
RECIPE = FOUR | {'STREHL_GLINT_LAYER_RING': 'layer', 'STREHL_SITE_HITS': 'reject', 'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}
CPU = {'STREHL_GPU_FOLD': 'off'}
WAYS = {'plain, processor': FOUR | CPU, 'recipe, processor': RECIPE | CPU, 'recipe, card': RECIPE | {'STREHL_GPU_FOLD': 'auto'}}


def render(program, stack, switches):
    with tempfile.TemporaryDirectory() as d:
        env = {k: v for k, v in os.environ.items() if not k.startswith('STREHL_')} | switches
        env |= {'LOCALAPPDATA': d, 'STREHL_CACHE_DIR': d + '/cache', 'STREHL_WARPMAP': str(stack / 'map.txt')}
        done = subprocess.run([program, 'stack', str(stack / 'made'), '--merge', 'pyramid', '--srgb', '--out', d + '/photo.tiff', '--linear-master', d + '/master.tiff'],
                              env=env, capture_output=True)
        assert done.returncode == 0, done.stderr.decode('utf-8', 'replace')[-2000:]
        build = subprocess.run([program, '--version'], capture_output=True, text=True).stdout.split('(')[1].split(')')[0].encode()
        both = [pathlib.Path(d, n).read_bytes() for n in ('photo.tiff', 'master.tiff')]
        # The picture carries the program's own name; what is left must be equal.
        both[0] = both[0].replace(build, b'')
        return [hashlib.sha256(b).hexdigest()[:16] for b in both]


bad = 0
for stack in map(pathlib.Path, stacks):
    for way, switches in WAYS.items():
        a, b = render(old, stack, switches), render(new, stack, switches)
        bad += a != b
        print(stack.name, way, 'EQUAL' if a == b else 'DIFFERENT', *a, *([] if a == b else b), flush=True)
    c = render(new, stack, RECIPE | CPU | {'STREHL_PYRAMID_PITS': 'two-reads'})
    print(stack.name, 'the form', 'differs' if c[1] != render(new, stack, RECIPE | CPU)[1] else 'THE SAME: the check cannot fail', *c, flush=True)
    with tempfile.TemporaryDirectory() as d:
        raws = sorted((stack / 'made').glob('*.straw'), key=lambda p: p.name)
        files = hashlib.sha256(''.join('%s\t%d\n' % (p.name, p.stat().st_size) for p in raws).encode()).hexdigest()
        recipe = pathlib.Path(d, 'made.recipe.toml')
        recipe.write_text('format = 0\n[stack]\nlabel = "made"\nfiles = "%s"\nplacement = "%s"\n[engine]\narguments = ["--merge", "pyramid", "--srgb"]\n[engine.settings]\npixel_shift = "remosaic"\n'
                          '[merge]\nglint_ring = "layer"\nhaze = "relative-contrast"\nstrikes = "reject"\npits = "two-reads"\n' % (files, hashlib.sha256((stack / 'map.txt').read_bytes()).hexdigest()), 'utf-8')
        env = {k: v for k, v in os.environ.items() if not k.startswith('STREHL_')} | CPU | {'LOCALAPPDATA': d, 'STREHL_CACHE_DIR': d + '/cache', 'STREHL_WARPMAP': str(stack / 'map.txt')}
        done = subprocess.run([new, 'stack', str(stack / 'made'), '--merge', 'pyramid', '--srgb', '--recipe', str(recipe), '--out', d + '/photo.tiff', '--linear-master', d + '/master.tiff'], env=env, capture_output=True)
        assert done.returncode == 0, done.stderr.decode('utf-8', 'replace')[-2000:]
        same = hashlib.sha256(pathlib.Path(d, 'master.tiff').read_bytes()).hexdigest()[:16] == c[1]
        made = tomllib.loads(pathlib.Path(d, 'master.tiff.made.toml').read_text('utf-8'))
        print(stack.name, 'the form by a recipe:', 'the same master' if same else 'ANOTHER MASTER', 'marks', made['marks'], 'owed', [x[:60] for x in made['owed'] if 'pits' in x.lower()], flush=True)
        bad += not (same and 'NOT CLEARED' in made['marks'] and 'NOT TIMED' in made['marks'])
sys.exit(bad)
