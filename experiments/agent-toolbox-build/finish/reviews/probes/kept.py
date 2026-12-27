import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
# kept.py: each kept thing of the finish taken away or changed in turn, on the chosen merge
import json, os, pathlib, shutil, contextlib, io
sys.path.insert(0, r'C:\strehl-scratch\impl\wt\tb-review-finish\scripts'); sys.dont_write_bytecode = True
import bench
R = sys.modules['bench.remake']; B = pathlib.Path('G:/strehl-work/tb-review-finish'); F = R.ROOT / 'finishes'
S = bench.stack('G:/strehl-work/qf-pitcard/whole/scarab-unset/master.tiff')
def shifted(d):
    p = d / 'chosen/things.json'; t = p.read_text('utf-8'); assert '"source": [-120, -60]' in t; p.write_text(t.replace('"source": [-120, -60]', '"source": [-117, -60]'), 'utf-8')
def shifted_inside(d):
    p = d / 'dust.py'; t = p.read_bytes().decode(); assert t.count('a, b = r + dy, cc + dx') == 1; p.write_bytes(t.replace('a, b = r + dy, cc + dx', 'a, b = r + dy, cc + dx + 3 * (i == 3)').encode())
def black_outline(d):
    from PIL import Image; import numpy as np
    p = d / 'chosen/outline.png'; a = np.asarray(Image.open(p)).copy(); a[600:760, 2280:2460] = 0; Image.fromarray(a).save(p)
def no_pins(d):
    p = d / 'chosen/things.json'; k = json.loads(p.read_text('utf-8')); k['things']['crumbs'] = []; p.write_text(json.dumps(k), 'utf-8')
T = dict(outline_gone=lambda d: (d / 'chosen/outline.png').unlink(), outline_bitten=black_outline, light_gone=lambda d: (d / 'chosen/round-the-fills.npz').unlink(), list_gone=lambda d: (d / 'chosen/things.json').unlink(),
         crumbs_unlisted=no_pins, preview_gone=lambda d: (d / 'preview.jpg').unlink(), source_3px=shifted, source_3px_in_program=shifted_inside)
for name in sys.argv[1:] or T:
    R.ROOT = B / 'root'; shutil.rmtree(R.ROOT, ignore_errors=True); shutil.copytree(F, R.ROOT / 'finishes', ignore=shutil.ignore_patterns('__pycache__')); T[name](R.ROOT / 'finishes/green-scarab-a2')
    said = io.StringIO()
    try:
        with contextlib.redirect_stdout(said): got = bench.remake('green-scarab-a2', on=S, out=B / 'out/kept' / name / 'a.tif')
        end = f'made, same {got.same}'
    except Exception as why: end = f'{type(why).__name__}: ' + ' | '.join(str(why).splitlines())[:700]
    loud = [t.strip()[:120] for t in said.getvalue().splitlines() if 'THE ' in t and 'PIXELS as' not in t]
    print(f'== {name}: {end}\n   said {loud}', flush=True)
shutil.rmtree(R.ROOT, ignore_errors=True)
