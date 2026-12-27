from kit import *
import threading, psutil, ctypes
import pace, render, importlib
pace.ONE = r'Global\review-' + str(os.getpid()); c = Case('mutex')
def child(code): return subprocess.Popen([sys.executable, '-c', f'import sys, time, os; sys.path.insert(0, {str(pathlib.Path(pace.__file__).parent)!r}); import pace; pace.ONE = {pace.ONE!r}\n' + code], stdout=subprocess.PIPE, text=True)
# a program that dies holding it
p = child('b = pace._claim(); print("has", bool(b), flush=True); time.sleep(60)'); print('child', p.stdout.readline().strip(), '; taken here:', pace._taken()); p.kill(); p.wait(); print('after it was ended by force, taken:', pace._taken())
# a thread that ends without giving it back, handle still open in this program
hold = []; t = threading.Thread(target=lambda: hold.append(pace._claim())); t.start(); t.join(); print('a thread took it and ended; free for others:', not pace._taken()); hold[0](); 
# given back from another thread than took it
got = []; e = threading.Event(); t = threading.Thread(target=lambda: (got.append(pace._claim()), e.wait())); t.start(); time.sleep(.3); got[0](); p = child('print(pace._taken(), flush=True)'); print('given back by another thread while the taker lives; taken for others:', p.stdout.readline().strip()); e.set(); t.join(); print(' and once the taker ended:', pace._taken())
# no handles left behind by a wait of 20000 looks
me = psutil.Process(); a = me.num_handles(); [pace._taken() for _ in range(20000)]; print('handles', a, '->', me.num_handles())
# who else may open it: made by one with another security (another user's session): access denied is taken for "taken"
k = ctypes.WinDLL('kernel32', use_last_error=True); adv = ctypes.WinDLL('advapi32'); 
class SA(ctypes.Structure): _fields_ = [('n', ctypes.c_uint32), ('d', ctypes.c_void_p), ('i', ctypes.c_int)]
sd = ctypes.c_void_p(); adv.ConvertStringSecurityDescriptorToSecurityDescriptorW('D:(A;;GA;;;SY)', 1, ctypes.byref(sd), None)
k.CreateMutexW.restype = ctypes.c_void_p; h = k.CreateMutexW(ctypes.byref(SA(ctypes.sizeof(SA), sd, 0)), False, ctypes.c_wchar_p(pace.ONE)); print('made by a stranger who does not hold it; taken here:', pace._taken(), ctypes.get_last_error()); k.CloseHandle(ctypes.c_void_p(h)); print('and when he closed it:', pace._taken())
# exclusion: four whole jobs, two lock folders and none
print()
A, B = Case('mA'), Case('mB'); one = 'one=' + 'review-x' + str(os.getpid())
for k_, q in (('a1', A), ('a2', A), ('b1', B), ('n1', None), ('n2', None)):
    q2 = q or A; env = dict(q2.env); 
    if q is None: env.pop('BENCH_LOCKS')
    q2.ps[k_] = subprocess.Popen([sys.executable, '-B', str(G / 'job.py'), 'new', 'whole', k_, '1.5', str(A.log), one, 'NEAR=2', 'times=2'], env=dict(env, BENCH_LANE=k_), stdout=open(A.d / f'out-{k_}.txt', 'w'), stderr=subprocess.STDOUT)
print('ended', A.until(lambda: all(p.poll() is not None for p in [*A.ps.values(), *B.ps.values()]), 110), A.overlaps(), 'left', A.left(), B.left())
