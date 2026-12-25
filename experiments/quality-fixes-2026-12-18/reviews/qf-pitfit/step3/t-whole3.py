"""The author's third command on made stacks: a whole render BY A RECIPE with the driver's own machine settings, which keeps a place; the place folded again as it was filled.
Then what must fail: the place without the form, and one sample beside."""
import sys, json, numpy as np; from made import *
from bench import render
MACHINE = {k: v for k, v in render.MACHINE.items()} | {'STREHL_GPU_FOLD': 'off'}
SET = open('C:/strehl-scratch/impl/wt/qf-review-pitdiscs/experiments/agent-toolbox-3/recipe/green-scarab.recipe.toml', encoding='utf-8').read().split('[engine.settings]')[1].split('\n\n')[0].split('\n', 1)[1]
def recipe(made, arm, place):
    d = H / 'made' / made; raws = sorted((d / 'made').glob('*.straw'), key=lambda p: p.name); files = hashlib.sha256(''.join('%s\t%d\n' % (p.name, p.stat().st_size) for p in raws).encode()).hexdigest()
    keep = ', "--keep-window", "%s", "--window-store", "%s"' % (place, (H / 'made-out' / f'store-{made}').as_posix()) if arm == 'form' else ''
    f = H / 'made' / f'{made}-{arm}.toml'; f.write_text('format = 0\n[stack]\nlabel = "made"\nfiles = "%s"\nplacement = "%s"\n[engine]\narguments = ["--merge", "pyramid", "--srgb"%s]\n[engine.settings]\n%s\n[merge]\nglint_ring = "layer"\nhaze = "relative-contrast"\nstrikes = "reject"\n%s' % (files, hashlib.sha256((d / 'map.txt').read_bytes()).hexdigest(), keep, SET, 'pits = "two-reads"\n' if arm == 'form' else '')); return f
for job in sys.argv[1:]:
    made, place = job.split(':'); shutil.rmtree(H / 'made-out' / f'store-{made}', ignore_errors=True)
    keep = ['--keep-window', place, '--window-store', H / 'made-out' / f'store-{made}'] if place else []
    for arm in ('unset', 'form'):
        r = stack('s3', made, f'{made}-recipe-{arm}', {}, ['--recipe', recipe(made, arm, place), *(keep if arm == 'form' else [])], base=MACHINE)
        print(made, arm, 'exit', r[0], '%.0f s' % r[2], r[3], {k: v[1] for k, v in r[4].items() if 'tiff' in k}, [x[:200] for x in r[1] if 'Error' in x or 'second read' in x or x.startswith('highlights')], flush=True)
        if r[0]: print(r[1][-6:])
    if not place or r[0]: continue
    kept, = (H / 'made-out' / f'store-{made}').glob('**/window.json'); head = json.loads(kept.read_text('utf-8')); (x0, y0, w, h), (x, y, a, b) = head['rect'], head['place']; got = {}
    for n, more in (('as filled', []), ('without the form', ['--set', 'STREHL_PYRAMID_PITS=off'])):
        out = H / 'made-out' / f'win-{made}'; shutil.rmtree(out, ignore_errors=True); q = run('s3', ['window', kept.parent, '--as-filled', '--on', 'processor', '--out', out, *more], {'STREHL_DECODE_THREADS': '4', 'STREHL_PYRAMID_WORKERS': '2'}, 'win-' + made)
        if q[0]: print(q[1][-4:]); continue
        got[n] = np.fromfile(out / 'light-processor.f32', '<f4').reshape(-1, h, w)
    whole = np.fromfile(kept.parent / 'whole.f32', '<f4').reshape(-1, h, w); cut = lambda z, s=0: z[:, y // 2 - y0:(y + b) // 2 - y0, x // 2 - x0 + s:(x + a) // 2 - x0 + s]
    print('   place', head['place'], 'kept', head['rect']); [print('   %-18s farthest %.4f DN, %d of %d differ' % (n, np.abs(cut(whole) - cut(g)).max(), (cut(whole) != cut(g)).sum(), cut(g).size)) for n, g in got.items()]; print('   one sample beside  farthest %.1f DN; the whole kept rectangle, edges too: %.3f DN' % (np.abs(cut(whole) - cut(got['as filled'], 1)).max(), np.abs(whole - got['as filled']).max()), flush=True)
