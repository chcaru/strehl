"""Round five, (b): the author's second form, five who ask 400 ms apart, while the whole program is held still now and then for longer than that, as a PC does that stalls. stall6.py <programs> <at once> <rounds each> <stalls a program, 0 for none>"""
import os
from kit import *
import ctypes, random; from ctypes import wintypes as w; from concurrent.futures import ThreadPoolExecutor
N, M, K, S = map(int, sys.argv[1:5]); nt = ctypes.WinDLL('ntdll'); X = R / 'probes/lib6.exe'; PIDS = open(R / 'round5/hands.pids', 'a'); ENV = os.environ | {'R6_ROUNDS': str(K), 'R6_PAUSE': '400'}
def one(i):
    p = subprocess.Popen([str(X), 'r6_who', '--nocapture'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=ENV); PIDS.write(f'{p.pid} stall\n'); PIDS.flush(); r = random.Random(i); held = 0
    while p.poll() is None and held < S:
        time.sleep(r.uniform(.5, 1.5))
        if p.poll() is None:
            nt.NtSuspendProcess(w.HANDLE(int(p._handle)))
            try: time.sleep(.7)
            finally: nt.NtResumeProcess(w.HANDLE(int(p._handle)))
            held += 1
    return p.communicate()[0], held
with ThreadPoolExecutor(M) as P: O = list(P.map(one, range(N)))
T = [re.search(r'BEGAN (\d+); .*began (\d+); .*ASKED (\d+), by (\d+) us.*ask (\d+) us', o) for o, _ in O]; assert all(T), [o[-500:] for (o, _), t in zip(O, T) if not t][:1]
c = lambda k: sum(int(t[k]) for t in T); say(f'{N} programs, {M} at once, {K} rounds each, held still {sum(h for _, h in O)} times for 0.7 s'); say('  served in another order than they began', c(1)); say('  asked in another order than they began', c(2)); say('  served in another order than they asked', f'{c(3)}, by {max(int(t[4]) for t in T)} us at the most'); say('  longest between two who ask, ms', max(int(t[5]) for t in T) // 1000)
