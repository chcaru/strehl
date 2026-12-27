from kit import *
import psutil
B = 'C:/Program Files/Git/usr/bin/bash.exe'; J = (G / 'job.py').as_posix()
def one(kind, whose):
    c = Case(f'gap-{kind}-{whose}'); d = c.d.as_posix()
    inner = [sys.executable.replace('\\', '/'), '-B', J, 'new', 'whole', 'INNER', '1', c.log.as_posix(), 'SETTLE_S=60', 'NEAR=2']
    line = ' '.join(f'"{w}"' for w in inner); w = lambda n, t: (c.d / n).write_text(t, newline='\n')
    w('leaf.sh', line + '\nx=$?\nexit $x\n'); w('exec.sh', 'exec ' + line + '\n'); w('two.sh', f'bash {d}/leaf.sh\necho done\n'); w('three.sh', f'bash {d}/two.sh | cat\necho done\n')
    w('timeout.sh', f'timeout 60 bash {d}/leaf.sh\necho done\n'); w('sub.sh', f'( bash {d}/leaf.sh )\nx=$(bash -c true)\necho done\n'); w('back.sh', f'bash {d}/leaf.sh &\nwait\n'); w('orphan.sh', f'(bash {d}/leaf.sh &)\nsleep .2\n'); w('nohup.sh', f'nohup {line} > {d}/no.txt 2>&1 &\n')
    cmd = inner if kind == 'direct' else ['pwsh', '-NoProfile', '-Command', f'& "{B}" {d}/two.sh'] if kind == 'pwsh' else [B, '-c', f'export PATH=/usr/bin:$PATH; bash {d}/{kind}.sh; echo done']
    hold = 'import sys, os, pathlib, subprocess, time; d = pathlib.Path(sys.argv[1]); d.mkdir(); (d / "owner.txt").write_text(f"a-lane its suite pid {os.getpid()} 2026-12-26 20:40:00\\n"); '
    out = open(c.d / 'w.txt', 'w'); env = dict(c.env, BENCH_LANE='x'); mine = []
    if whose == 'parent': mine.append(subprocess.Popen([sys.executable, '-c', hold + 'subprocess.run(sys.argv[2:]); time.sleep(60)', str(c.d / 'gpu.lock'), *cmd], env=env, stdout=out, stderr=subprocess.STDOUT))
    else:
        mine.append(subprocess.Popen([sys.executable, '-c', hold + 'time.sleep(60)', str(c.d / 'gpu.lock')])); c.until(lambda: (c.d / 'gpu.lock/owner.txt').exists(), 5); time.sleep(.3)
        mine.append(subprocess.Popen(cmd, env=env, stdout=out, stderr=subprocess.STDOUT))
    t = time.time(); r = 'WAITS'; said = lambda: ' '.join(' '.join(f.read_text(errors='replace').split()) for f in (c.d / 'w.txt', c.d / 'no.txt') if f.exists())
    while time.time() - t < 9:
        if 'Nothing was started. First give' in said(): r = 'refuses, ' + ('not known' if 'nobody can say' in said() else 'sees the parent'); break
        time.sleep(.1)
    print(f'{kind:8} {whose:8} {r} ({time.time() - t:.1f} s)', flush=True)
    for p in psutil.process_iter(['cmdline']):
        if any(d in x.replace('\\', '/') for x in p.info['cmdline'] or []) and p.pid != os.getpid(): 
            try: p.kill()
            except psutil.Error: pass
for k in ('direct', 'leaf', 'exec', 'two', 'three', 'timeout', 'sub', 'back', 'orphan', 'nohup', 'pwsh'):
    for h in ('parent', 'stranger'): one(k, h)
