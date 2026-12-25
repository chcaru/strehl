"""Whole renders of made stacks, each under the PC's one lock. Used by the t-*.py beside it."""
import hashlib, json, os, pathlib, re, shutil, subprocess, sys, threading, time
import psutil
from bench import render
H = pathlib.Path('G:/strehl-work/qf-review-pitfit'); QUIET = pathlib.Path('C:/strehl-scratch/impl/locks/quiet.flag')
X = dict(s4='G:/strehl-work/qf-pitfit/bin/strehl-s4.exe', s3='G:/strehl-work/qf-pitfit/bin/strehl-s3.exe', main='G:/strehl-work/tb-build-p1/bin/strehl-merged.exe', c1='G:/strehl-work/qf-pitfit/bin/strehl-c1.exe', s2='G:/strehl-work/qf-pitfit/bin/strehl-s2.exe')
FOUR = {'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_GPU_FOLD': 'off', 'STREHL_DECODE_THREADS': '4', 'STREHL_READ_AHEAD_MB': '2048', 'STREHL_PYRAMID_WORKERS': '4'}
HAZE = {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}; RECIPE = FOUR | HAZE | {'STREHL_GLINT_LAYER_RING': 'layer', 'STREHL_SITE_HITS': 'reject'}; PITS = {'STREHL_PYRAMID_PITS': 'two-reads'}
sha = lambda b: hashlib.sha256(b).hexdigest()[:12]
BUILD = {k: subprocess.run([v, '--version'], capture_output=True, text=True).stdout.split('(')[1].split(')')[0] for k, v in X.items()}
def run(who, args, env, name, hook=None):
    """(exit, what it said, seconds, private GB at most by its own lines)."""
    e = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_', 'BENCH_'))} | {k: str(H / v) for k, v in (('LOCALAPPDATA', 'local'), ('TEMP', 'tmp'), ('TMP', 'tmp'))} | env
    while QUIET.exists(): time.sleep(2)
    with render.held(name, 14):
        cache = H / 'cache' / name; shutil.rmtree(cache, ignore_errors=True); e.setdefault('STREHL_CACHE_DIR', str(cache)); said = []; peak = {}; stage = ['start']; t = time.time()
        p = subprocess.Popen([X[who], *map(str, args)], env=e, stderr=subprocess.PIPE, stdout=subprocess.DEVNULL, stdin=subprocess.DEVNULL, creationflags=0x4000)
        def ear():
            for line in p.stderr:
                line = line.decode('utf-8', 'replace').rstrip(); said.append(line)
                for mark, s in (('decode ahead', 'first read'), ('folded          :', 'hand-over'), ('planes once more', 'second read'), ('came out as in the first', 'finish'), ('the fine sizes are the second', 'after')):
                    if mark in line: stage[0] = s
                if hook: hook(line, p)
        th = threading.Thread(target=ear); th.start(); me = psutil.Process(p.pid)
        while p.poll() is None:
            try: peak[stage[0]] = max(peak.get(stage[0], 0), me.memory_info().private / 2**30)
            except psutil.Error: break
            time.sleep(.02)
        p.wait(); th.join(); shutil.rmtree(cache, ignore_errors=True)
    (H / 'log').mkdir(exist_ok=True); (H / 'log' / f'w-{name}.txt').write_text('\n'.join(said), 'utf-8'); return p.returncode, said, time.time() - t, {k: round(v, 2) for k, v in peak.items()}
def stack(who, made, name, switches, more=(), hook=None, folder=None, base=RECIPE):
    out = H / 'made-out' / name; shutil.rmtree(out, ignore_errors=True); out.mkdir(parents=True); root = folder or H / 'made' / made
    r = run(who, ['stack', root / 'made', '--merge', 'pyramid', '--srgb', '--out', out / 'photo.tiff', '--linear-master', out / 'master.tiff', *more], base | {'STREHL_WARPMAP': str(root / 'map.txt')} | switches, name, hook)
    f = {}
    for p in sorted(out.rglob('*')):
        if p.is_file() and 'store' not in p.parts: b = p.read_bytes(); f[p.name] = (sha(b), sha(b.replace(BUILD[who].encode(), b'')), len(b))
    return (*r, f, out)
