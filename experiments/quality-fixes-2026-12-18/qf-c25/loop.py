"""Does the driver compile in the background while a program works the shader? python -B loop.py <seconds> <variant> ...
One line a variant: per 5 s, the thousand million cycles spent in the driver's compiler."""
import collections, pathlib, shutil, subprocess, sys, time      # noqa: E401
sys.path.insert(0, 'C:/strehl-scratch/impl/qf-c25')
import sample      # noqa: E402
keep = 'keep' in sys.argv; sys.argv = [x for x in sys.argv if x != 'keep']
secs = int(sys.argv[1])
for v in sys.argv[2:]:
    d = pathlib.Path('C:/strehl-scratch/impl/qf-c25/cache') / ('loop-' + v)
    if not keep: shutil.rmtree(d, ignore_errors=True)      # noqa: E702
    d.mkdir(exist_ok=True)
    p = subprocess.Popen([f'G:/strehl-work/qf-c25/target/release/warm-{v}.exe', str(d), str(secs)], stdout=subprocess.PIPE, text=True)
    t0, by = time.time(), collections.Counter()
    while p.poll() is None:
        a = time.time() - t0
        try: mods = sample.modules(p.pid)      # noqa: E701
        except Exception: mods = []      # noqa: E701
        end = time.time() + 1
        h, _ = sample.run(p.pid, '', .01, lambda: time.time() > end or p.poll() is not None)
        for x, c in h.items():
            by[int(a) // 5, next((m[2].split('\\')[-1] for m in mods if m[0] <= x < m[1]), '?')] += c / 1e9
    print(v, [round(by[k, 'nvgpucomp64.dll'], 1) for k in range(secs // 5 + 1)], p.stdout.read().replace('\n', '; '), flush=True)
