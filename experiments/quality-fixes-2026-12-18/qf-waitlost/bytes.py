"""Whole renders of made stacks (kept by tests/pits-whole.rs under PITS_WHOLE_KEEP=1).
    python -B bytes.py same <main's program> <new program> <stack> ...     card and processor, the same bytes?
    python -B bytes.py planted <planted program> <stack> ...               a callback thrown away in the render: does it end, with the same bytes?"""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import hashlib, os, pathlib, re, subprocess, tempfile

FOUR = {'STREHL_PIXEL_SHIFT': 'remosaic'}
RECIPE = FOUR | {'STREHL_GLINT_LAYER_RING': 'layer', 'STREHL_SITE_HITS': 'reject', 'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}
WAYS = {'plain': FOUR, 'recipe': RECIPE}


def render(program, stack, fold, switches):
    with tempfile.TemporaryDirectory() as d:
        env = {k: v for k, v in os.environ.items() if not k.startswith(('STREHL_', 'PROBE_'))} | switches
        env |= {'STREHL_GPU_FOLD': fold, 'LOCALAPPDATA': d, 'TEMP': d, 'TMP': d, 'STREHL_CACHE_DIR': d + '/cache', 'STREHL_WARPMAP': str(stack / 'map.txt'),
                'STREHL_DECODE_THREADS': '4', 'STREHL_READ_AHEAD_MB': '2048', 'STREHL_PYRAMID_WORKERS': '2'}
        done = subprocess.run([program, 'stack', str(stack / 'made'), '--merge', 'pyramid', '--srgb', '--out', d + '/photo.tiff', '--linear-master', d + '/master.tiff'],
                              env=env, capture_output=True, timeout=280)
        said = done.stderr.decode('utf-8', 'replace')
        if done.returncode:
            return None, said
        import tifffile
        both = [tifffile.imread(d + '/' + n) for n in ('photo.tiff', 'master.tiff')]      # the pixels: the picture's header holds the program's own name
        if os.environ.get('CHECK_FAILS') and 'strehl-new' in program: both[1].reshape(-1).view('u1')[1000] ^= 1
        both = [str((a.dtype, a.shape)).encode() + a.tobytes() for a in both]
        return [hashlib.sha256(b).hexdigest()[:16] for b in both], said


bad = 0
what, *rest = sys.argv[1:]
rest = [str(pathlib.Path(r).resolve()) for r in rest]
if what == 'same':
    old, new, *stacks = rest
    for stack in map(pathlib.Path, stacks):
        for way, switches in WAYS.items():
            seen = []
            for fold in os.environ.get('FOLDS', 'off on').split():
                a, b = (render(p, stack, fold, switches) for p in (old, new))
                assert a[0] and b[0], (a[1] + b[1])[-3000:]
                same = a[0] == b[0]; bad += not same; seen.append(b[0])
                print(stack.name[:20], way, 'fold', fold, *b[0], 'EQUAL to main' if same else 'DIFFERENT from main', '| lost:', 'gpu lost' in b[1], flush=True)
            if len(seen) == 2: print(stack.name[:20], way, 'card and processor', 'EQUAL' if seen[0] == seen[1] else 'DIFFERENT', flush=True)
else:
    program, *stacks = rest
    for stack in map(pathlib.Path, stacks):
        plain = render(program, stack, 'on', RECIPE)
        assert plain[0], plain[1][-3000:]
        print(stack.name[:20], 'nothing planted', *plain[0], '|', *re.findall(r'probe : (.*)', plain[1])[-1:], flush=True)
        watched = {'STREHL_UI_PROGRESS': '1'}
        for plant in [{'PROBE_MAPS': '3'} | watched, {'PROBE_MAPS': '3', 'PROBE_BARE': '1'} | watched] if os.environ.get('MAPS') else [{'PROBE_UPLOAD': '5'}, {'PROBE_UPLOAD': '5', 'PROBE_BARE': '1'}]:
            made, said = render(program, stack, 'on', RECIPE | plant)
            print(stack.name[:20], plant, 'planted' if 'probe           : thrown' in said else 'NOT MET', '->', 'STOPPED' if made is None else 'ended, ' + ('the same bytes' if made == plain[0] else 'OTHER BYTES'), flush=True)
            for line in said.splitlines():
                if re.match(r'(gpu lost|gpu device|probe|evidence file|Error|error)', line.strip()): print('     ', line.strip()[:230], flush=True)
            if made is None: print('     ', ' / '.join(said.strip().splitlines()[-3:])[:400], flush=True)
sys.exit(bad)
