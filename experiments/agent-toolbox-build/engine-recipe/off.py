"""Off, by bytes, on the processor and on the card: python -B off.py <main's exe> <this branch's exe> <kept stack folder>
The folder is the drawn stack that recipes.py names: large enough for the restoration to be measured. With a control that must fail."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import hashlib, os, tifffile, pathlib, shutil, subprocess
main, mine, big = map(pathlib.Path, sys.argv[1:4]); G = pathlib.Path('G:/strehl-work/tb-engine-recipe')
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/tb-engine-recipe/scripts')
os.environ.update(BENCH_LOCKS=r'C:\strehl-scratch\impl\locks', BENCH_LANE='tb-engine-recipe', BENCH_HOME=str(G/'home'), BENCH_STORE=str(G/'store'), BENCH_PROGRAM=str(mine)); os.environ.pop('BENCH_NEED_GB', None)
from bench import render
sha = lambda p: hashlib.file_digest(open(p, 'rb'), 'sha256').hexdigest()
base = {k: v for k, v in os.environ.items() if not k.startswith('STREHL_')}
RECIPE = {'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_GLINT_LAYER_RING': 'layer', 'STREHL_SITE_HITS': 'reject', 'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast', 'STREHL_WARPMAP': str(big / 'map.txt'),
          'STREHL_OPTICAL_RESTORE_CUTOFF': '0.68,0.76,0.88', 'STREHL_DECODE_THREADS': '4', 'STREHL_READ_AHEAD_MB': '2048', 'STREHL_PYRAMID_WORKERS': '2'}
def go(exe, name, on, more=None):
    out = G / 'off' / f'{name}-{on}'; shutil.rmtree(out, ignore_errors=True); out.mkdir(parents=True)
    env = base | RECIPE | {'STREHL_GPU_FOLD': on} | (more or {}) | {'LOCALAPPDATA': str(out / 'cache'), 'STREHL_CACHE_DIR': str(out / 'cache')}
    env = {k: v for k, v in env.items() if v is not None}
    with render.held('off ' + name, need=14):
        r = subprocess.run([str(exe), 'stack', str(big / 'made'), '--merge', 'pyramid', '--srgb', '--out', str(out / 'photo.tiff'), '--linear-master', str(out / 'master.tiff')], env=env, capture_output=True, text=True, errors='replace')
    (out / 'log.txt').write_text(r.stderr, 'utf-8')
    assert r.returncode == 0, r.stderr[-2000:]
    said = r.stderr; card = 'accumulated on the device' in said
    print(name, on, 'card' if card else 'processor', '| restored', 'optical restore : ON (' in said, '| given', 'nothing measured here' in said, '|', sha(out / 'master.tiff')[:16], sha(out / 'photo.tiff')[:16], '| beside', sorted(p.name for p in out.iterdir() if p.is_file()), flush=True)
    return out, (sha(out / 'master.tiff'), hashlib.sha256(tifffile.imread(out / 'photo.tiff').tobytes()).hexdigest())      # the photograph's samples: its Software tag names the build
for on in ('off', 'on'):
    a = go(main, 'main', on); b = go(mine, 'mine', on); print('  OFF: the same bytes as main:', a[1] == b[1])
    f = b[0] / 'master.tiff.finish.json'
    c = go(mine, 'given', on, {'STREHL_RESTORE_FROM': str(f), 'STREHL_OPTICAL_RESTORE_CUTOFF': None}); print('  its own restoration given back: the same bytes:', c[1] == b[1])
    d = go(mine, 'off-switch', on, {'STREHL_OPTICAL_RESTORE': 'off'}); print('  CONTROL, no restoration: the same bytes:', d[1] == b[1])
