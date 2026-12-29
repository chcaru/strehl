"""turns.py N AT_ONCE: the class Turns of test-bench-p1.py N times, so many at once, beside four loops below normal on the same eight cores. Before each start it looks at
the flag of this PC and at the room, and waits. All that it starts ends with it: jobs of Windows hold them."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import concurrent.futures as cf, contextlib, os, pathlib, re, subprocess, tempfile, threading, time
W = 'C:/strehl-scratch/impl/wt/tb-review-wholejobs4/scripts'
sys.path.insert(0, W + '/bench'); import pace, psutil
psutil.Process().cpu_affinity(list(range(20, 28)))
N, AT, FLAG = int(sys.argv[1]), 8, pathlib.Path('C:/strehl-scratch/impl/locks/quiet.flag')
door, bad, took = threading.Lock(), [], []
def one(k):
    with door:
        while FLAG.exists() or pace.room()[0] < 8: time.sleep(20)
    at, t = pathlib.Path(tempfile.mkdtemp(prefix=f'turns-{k}-')), time.time()
    log = at / 'log.txt'
    with open(log, 'w') as f, pace.Started([sys.executable, '-B', W + '/test-bench-p1.py', 'Turns'], stdout=f, stderr=subprocess.STDOUT, env=os.environ | {'TEMP': str(at), 'TMP': str(at)}) as p: p.wait()
    took.append(time.time() - t)
    said = log.read_text('utf-8', 'replace')
    if p.returncode or 'OK' not in said:
        bad.append(k); print('FAILED', k, said[-2500:], flush=True)
    if len(took) % 10 == 0: print(len(took), 'done,', len(bad), 'failed; one takes', round(min(took)), 'to', round(max(took)), 's', flush=True)
code = "import subprocess, sys\nks = [subprocess.Popen([sys.executable, '-c', 'while 1: sum(range(100000))'], creationflags=0x4000) for _ in range(4)]\nks[0].wait()"
with pace.Started([sys.executable, '-c', code]), cf.ThreadPoolExecutor(AT) as pool: list(pool.map(one, range(N)))
print(N - len(bad), 'of', N, re.sub('', '', ''), flush=True)
