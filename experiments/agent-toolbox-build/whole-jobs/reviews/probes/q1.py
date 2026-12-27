from kit import *
import psutil
# point 1 again, with the wrappers that lanes really use: python -> job; python -> Git Bash -> job; python -> Git Bash -> script -> job. Lock text by the bench, or by hand with ` pid N `.
B = 'C:/Program Files/Git/usr/bin/bash.exe'
def lineage(kind, hand):
    c = Case(f'par-{kind}-{"hand" if hand else "bench"}'); J = (G / 'job.py').as_posix()
    inner = [sys.executable.replace('\\', '/'), '-B', J, 'new', 'whole', 'INNER', '1', c.log.as_posix(), 'SETTLE_S=6', 'BACK_S=8', 'AGAIN_S=3', 'NEAR=2']
    line = ' '.join(f'"{w}"' for w in inner)
    (c.d / 'suite.sh').write_text(line + '\nx=$?\nexit $x\n'); (c.d / 'outer.sh').write_text(f'bash {(c.d / "suite.sh").as_posix()}\necho done\n')
    cmd = {'python': inner, 'bash-c': [B, '-c', 'export PATH=/usr/bin:$PATH; ' + line + '; echo done'], 'bash-script': [B, '-c', f'export PATH=/usr/bin:$PATH; bash {(c.d / "outer.sh").as_posix()}; echo done']}[kind]
    if hand:
        w = subprocess.Popen([sys.executable, '-c', 'import sys, os, pathlib, subprocess; d = pathlib.Path(sys.argv[1]); d.mkdir(); (d / "owner.txt").write_text(f"a-lane its suite pid {os.getpid()} 2026-12-26 19:40:00\\n"); subprocess.run(sys.argv[2:])', str(c.d / 'gpu.lock'), *cmd], env=dict(c.env, BENCH_LANE='x'), stdout=open(c.d / 'w.txt', 'w'), stderr=subprocess.STDOUT)
    else: w = c.go('old', 'pace', 'wrapper', .1, child='|'.join(cmd))
    t = time.time(); up = 0
    while time.time() - t < 22 and w.poll() is None: up += (c.d / 'quiet.flag').exists() * .1; time.sleep(.1)
    said = ((c.d / 'w.txt') if hand else c.d / 'out-wrapper.txt').read_text(errors='replace')
    print(f'{kind:12} {"by hand" if hand else "bench  "}: refused {"Nothing was started. First give" in said}, ended {w.poll() is not None} after {time.time() - t:.0f} s, sign stood {up:.0f} s', flush=True)
    for p in ([psutil.Process(w.pid)] + psutil.Process(w.pid).children(recursive=True) if w.poll() is None else []): p.kill()
    for p in psutil.process_iter(['cmdline']):
        if str(c.log.as_posix()) in (p.info['cmdline'] or []): p.kill()
for k in ('python', 'bash-c', 'bash-script'):
    for h in (False, True): lineage(k, h)
