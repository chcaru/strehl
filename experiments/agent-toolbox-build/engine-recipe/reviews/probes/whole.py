"""Whole renders of a SMALL DRAWN stack, the switch in every odd setting: python -B whole.py"""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import hashlib, json, os, pathlib, re, shutil, subprocess
G = pathlib.Path('G:/strehl-work/tb-review-engine-recipe'); T = pathlib.Path('C:/strehl-scratch/impl/wt/tb-review-engine-recipe')
MAIN, MINE = 'G:/strehl-work/help-run/bin/strehl-main-6fb285dc6.exe', str(G/'bin/strehl-0a1d03718.exe')
os.environ.update(BENCH_STORE=str(G/'store'), BENCH_HOME=str(G/'home'), BENCH_LANE='tb-review-engine-recipe', BENCH_PROGRAM=MINE, BENCH_LOCKS=r'C:\strehl-scratch\impl\locks')
sys.path.insert(0, str(T/'scripts'))
import tifffile, bench
from bench import render
m = bench.made_stack(); four, one = str(m.stack), str(m.single)
base = {k: v for k, v in os.environ.items() if not k.startswith('STREHL_')} | {k: '4' for k in ('STREHL_DECODE_THREADS',)} | {'STREHL_READ_AHEAD_MB': '2048', 'STREHL_PYRAMID_WORKERS': '2'}
W = G/'whole'; shutil.rmtree(W, ignore_errors=True); W.mkdir(); sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()[:12]
R4 = {'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_GLINT_LAYER_RING': 'layer', 'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}
def go(name, exe=MINE, stack=four, more=None, args=(), fold='on', out=None, master='master.tiff', show=True):
    o = out or W/name; o.mkdir(exist_ok=True)
    env = base | (R4 if stack == four else {}) | {'STREHL_GPU_FOLD': fold, 'STREHL_CACHE_DIR': str(W/'cache'), 'LOCALAPPDATA': str(W/'cache')} | (more or {})
    env = {k: v for k, v in env.items() if v is not None}
    r = subprocess.run([exe, 'stack', stack, '--merge', 'pyramid', '--srgb', '--out', str(o/'photo.tiff'), '--linear-master', str(o/master), *args], env=env, capture_output=True, text=True, encoding='utf-8', errors='replace')
    (o/f'log-{name}.txt').write_text(r.stderr, 'utf-8'); e = r.stderr
    files = sorted(p.name for p in o.iterdir() if not p.name.startswith('log-'))
    px = hashlib.sha256(tifffile.imread(o/'photo.tiff').tobytes()).hexdigest()[:12] if (o/'photo.tiff').exists() else None
    said = [l for l in e.splitlines() if re.search(r'STREHL_RESTORE_FROM|written down beside|took away|kernels given|does not say which', l)]
    err = ' '.join(e[e.find('Error'):].split())[:420] if r.returncode else ''
    if show: print(f'{name} [{fold}] exit {r.returncode} | master {sha(o/master) if (o/master).exists() else None} photo px {px} | {files}\n     ' + '\n     '.join(x[:260] for x in said) + (('\n     ' + err) if err else ''), flush=True)
    return o, e
with render.held('review whole drawn', need=14):
    for f in ('on', 'off'):
        go('main', MAIN, fold=f); go('mine', fold=f)
    # A record with made kernels for this stack: any record of the bench's own, its identity and its kernels put in.
    rec = json.loads((pathlib.Path('G:/strehl-work/tb3-window/store3/0d51e8906c6fe35784abf9c0/finish.json')).read_text())
    rec |= {'key': None, 'files': render.identity(four), 'from': 'made for a test'}
    g = W/'given.json'; g.write_text(json.dumps(rec)); F = {'STREHL_RESTORE_FROM': str(g)}
    for f in ('on', 'off'): go('given', more=F, fold=f)
    go('given again from what it left', more={'STREHL_RESTORE_FROM': str(W/'given/master.tiff.finish.json')})
    go('given, layer off', more=F | {'STREHL_GLINT_LAYER': 'off'}); go('given, pits', more=F | {'STREHL_PYRAMID_PITS': 'two-reads'})
    go('given, one exposure', more=F | {'STREHL_PYRAMID_ONE_EXPOSURE': 'on', 'STREHL_SITE_LIFT_DETAIL': 'whole'})
    go('given, noise gate off', more=F | {'STREHL_RESTORE_NOISE_GATE': 'off'}); go('given, chroma measured', more=F | {'STREHL_CHROMA_FILTER': 'measured'})
    go('given, dump asked', more=F | {'STREHL_OPTICAL_RESTORE_DUMP': str(W/'dump')})
    # who it is of
    go('one shot a plane', stack=one, more=F); go('one shot a plane, restore on', stack=one, more=F | {'STREHL_OPTICAL_RESTORE': 'on'})
    r1 = dict(rec); r1.pop('files'); (W/'older.json').write_text(json.dumps(r1))
    go('older form, one shot a plane, restore on', stack=one, more={'STREHL_RESTORE_FROM': str(W/'older.json'), 'STREHL_OPTICAL_RESTORE': 'on'})
    go('older form', more={'STREHL_RESTORE_FROM': str(W/'older.json')})
    go('limit 8', more=F, args=('--limit', '8')); go('empty word', more={'STREHL_RESTORE_FROM': ' '})
    go('region-only words', more=F, args=('--demosaic',))
    # stale files: a restored master, then an unrestored one, then somebody's own file of that name
    o = W/'same'; go('same-1', more=F, out=o); go('same-2', more={}, out=o)
    (o/'master.tiff.finish.json').write_text('{"mine": 1}'); go('same-3 a file of my own there', out=o); print('     mine stands:', (o/'master.tiff.finish.json').read_text()[:20] if (o/'master.tiff.finish.json').exists() else 'GONE')
    go('same-4 a file of my own there, restored', more=F, out=o); print('     mine stands:', (o/'master.tiff.finish.json').read_text()[:20])
    go('partial', more=F, master='master.partial.tiff')
    d = W/'ro'; d.mkdir(); (d/'master.tiff.finish.json').mkdir(); go('cannot be written', more=F, out=d)
    go('main ignores it', MAIN, more=F)
