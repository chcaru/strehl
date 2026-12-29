"""Round five, (b): the author's second form (five who ask 400 ms apart, their files open), from a program that is on the disk only, 36 at once, as it was when 13 of 200 failed. Each batch gets a fresh copy that Windows does not hold in memory. cold7.py <batches> <at once>"""
import os
from kit import *
import ctypes; from concurrent.futures import ThreadPoolExecutor
B, M = int(sys.argv[1]), int(sys.argv[2]); X = R / 'probes/lib7.exe'; K = ctypes.WinDLL('kernel32'); K.CreateFileW.restype = ctypes.c_void_p; ENV = os.environ | {'R6_ROUNDS': '1', 'R6_PAUSE': '400'}; O = []
def flag():
    while os.path.exists(r'C:\strehl-scratch\impl\locks\quiet.flag'): time.sleep(5)
for b in range(B):
    flag(); y = R / f'tmp/cold7-{b}.exe'
    with open(X, 'rb') as i, open(y, 'wb') as o: o.write(i.read()); o.flush(); os.fsync(o.fileno())
    h = K.CreateFileW(ctypes.c_wchar_p(str(y)), 0x80000000, 7, None, 3, 0x20000000, None); K.CloseHandle(ctypes.c_void_p(h))
    with ThreadPoolExecutor(M) as P: o = list(P.map(lambda _: subprocess.run([str(y), 'r6_who', '--nocapture'], capture_output=True, text=True, env=ENV).stdout, range(M)))
    t = [re.search(r'BEGAN (\d+); .*began (\d+); .*ASKED (\d+), by (\d+) us.*ask (\d+) us', q) for q in o]; say(f'batch {b}', f'{len(t)} programs; in another order than they began: served {sum(int(q[1]) for q in t if q)}, asked {sum(int(q[2]) for q in t if q)}; served in another order than asked {sum(int(q[3]) for q in t if q)}, by {max(int(q[4]) for q in t if q)} us; longest between two who ask {max(int(q[5]) for q in t if q) // 1000} ms; no answer {sum(q is None for q in t)}'); O += [l for q in o for l in q.splitlines() if ': had [' in l]
    for _ in range(20):
        try: y.unlink(); break
        except PermissionError: time.sleep(.5)
for l in O[:12]: say('  ', l)
