"""One arm: pass 1 with another STREHL_HULL, then the two exports and their decode. Under locked.py (one ticket).

    python arm.py <out folder> [unclamped | per-level] [KEY=VALUE ...]        files are called nohull-* in both
The runner, the environment, the recipe and the presets are the finish lane's (render.py and dev.py, imported, read only); only its
work folders are moved into mine. The warp map is the default master's own. STREHL_HULL takes input-range (the default), per-level or
unclamped; any other value stops the program (pyramid.rs, hull_from).
"""
import json
import os
import pathlib
import subprocess
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/qf-javanicafinish/experiments/quality-fixes-2026-12-18/qf-javanicafinish/scripts')
import render as R  # noqa: E402

O = pathlib.Path(sys.argv[1])
F = pathlib.Path('C:/strehl-scratch/impl/qf-javanicafinish')
REC = pathlib.Path('C:/strehl-scratch/impl/wt/qf-javanicafinish/experiments/quality-fixes-2026-12-18/qf-javanicafinish/recipe/recipe.json')
MODE = sys.argv[2] if len(sys.argv) > 2 else 'unclamped'
assert MODE in ('unclamped', 'per-level')
O.mkdir(exist_ok=True)
R.WORK, R.LOCAL, R.LEDGER = O / 'work', O / 'local', O / 'ledger.txt'
assert R.sha(R.EXE).startswith('54092a1e55f27006')
ok, _ = R.job_stack('nohull', 'C:/strehl-scratch/impl/rig/caps/javanica/stack-1797937805213-651', str(O / 'nohull'),
                    {'STREHL_HULL': MODE, **dict(a.split('=', 1) for a in sys.argv[3:]), 'MAP_FROM': str(F / 'maps' / 'p1-infocus.warpmap.txt')})
if not ok:
    sys.exit('the render failed')
t = json.load(open(F / 'owner' / 'tags.json', encoding='utf-8'))[0]
env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
env['LOCALAPPDATA'] = str(R.LOCAL)
for p in ('HDR', 'Web'):
    a = O / ('nohull-%s.avif' % p)
    rc, stopped, _, _ = R.run_watched([R.EXE, 'develop', O / 'nohull' / 'master.tiff', '--recipe', REC, '--seed-ground-key', '--without-side-files',
                                       '--out', a, '--export-presets', F / 'owner' / 'export-presets.json', '--preset', p,
                                       '--artist', t['Artist'], '--copyright', t['Copyright']], env, O / ('dev-%s.log' % p))
    R.note('%s exit %d %s %s' % (p, rc, stopped, R.sha(a) if a.exists() else None))
    if rc or stopped:
        sys.exit('the export failed')
sys.path.insert(0, str(pathlib.Path(__file__).parent))
src = open(pathlib.Path(__file__).with_name('tile.py'), encoding='utf-8').read().split("\na = decode(")[0]      # tile.py's decode without its run
T = {'__file__': __file__}
exec(compile(src, 'tile.py', 'exec'), T)
(O / 'dec' / 'work').mkdir(parents=True, exist_ok=True)
T['W'] = O / 'dec'
T['decode'](O / 'nohull-HDR.avif', 9504, 6336, 'hdr')
T['decode'](O / 'nohull-Web.avif', 2546, 1697, 'web')
for n in ('hdr.npy', 'web.npy'):
    os.replace(O / 'dec' / 'work' / n, O / n)
subprocess.run([sys.executable, '-B', str(pathlib.Path(__file__).with_name('armstat.py')), 'C:/strehl-scratch/impl/qf-javanicahunt/kept', str(O), str(O / 'armstat.json')], check=True)
print('done')
