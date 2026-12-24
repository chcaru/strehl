"""One sampled later render in this lane's turn of the queue, with the time of each sample and its thread: when, and in which thread, does
the driver's compiler run?     python -B prof2.py <tag> <c24|unset|rule> <typ|dfly|p1>
No timing: other lanes may run beside it."""
import collections, json, os, subprocess, sys, time      # noqa: E401
import psutil
import lane25 as L, sample, time25b as T      # noqa: E401
tag, arm, st = sys.argv[1:4]
fresh = len(sys.argv) > 4
S = T.S; out = S / 'prof2' / tag; out.mkdir(parents=True, exist_ok=True)      # noqa: E702
cache = S / 'cache' / ('prof-first' if fresh else f't-{st}-{arm}')
if fresh:
    import shutil; shutil.rmtree(cache, ignore_errors=True); cache.mkdir()
env = L.base() | L.ENV | dict(STREHL_CACHE_DIR=str(cache), STREHL_HIGHLIGHT_REPORT=str(out / 'h.jsonl'), STREHL_FOLD_TRACE='1') | T.SW[arm]
if st in T.MAPS: env['STREHL_WARPMAP'] = T.MAPS[st]      # noqa: E701
exe = T.C24 if arm == 'c24' else T.EXE
ticket = L.acquire(tag, 27)
try:
    f = open(out / 'render.log', 'w', encoding='utf-8')
    p = subprocess.Popen([exe, 'stack', T.CAPS[st], '--merge', 'pyramid', '--srgb', '--out', str(out / 'result.tiff'), '--linear-master', str(out / 'master.tiff')], env=env, stdout=f, stderr=subprocess.STDOUT, creationflags=0x4000)
    t0 = time.time(); by, marks, seen = collections.Counter(), [], 0      # noqa: E702
    while p.poll() is None:
        a = time.time() - t0
        try:
            mods = sample.modules(p.pid)
        except Exception:
            mods = mods if a > 1 else []
        end = time.time() + 1.0
        h, r = sample.run(p.pid, '', .01, lambda: time.time() > end or p.poll() is not None)
        for x, v in h.items():
            by[(round(a), next((m[2].split('\\')[-1] for m in mods if m[0] <= x < m[1]), '?'))] += v / 1e9
        f.flush()
        n = open(out / 'render.log', encoding='utf-8', errors='replace').read().splitlines()
        marks.append((round(a), n[-1][:90] if n else '')); 
        if L.QUIET.exists() or L.gb() < 10: p.kill()      # noqa: E701
    print(tag, 'exit', p.returncode, 'wall %.1f' % (time.time() - t0), L.sha(out / 'master.tiff')[:16] if p.returncode == 0 else '')
finally:
    L.release(ticket)
    for x in ('master.tiff', 'result.tiff'): (out / x).unlink(missing_ok=True)      # noqa: E701
want = ('nvgpucomp64.dll', 'nvoglv64.dll', 'ntdll.dll', 'strehl-cli.exe')
for s, line in marks:
    print('%3d s ' % s, ' '.join('%s %6.1f' % (w[:9], by[(s, w)]) for w in want), ' ', line)
json.dump([[*k, v] for k, v in by.items()], open(out / 'by.json', 'w'))
