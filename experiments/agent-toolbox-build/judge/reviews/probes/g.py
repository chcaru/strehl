import sys, os; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(float(os.environ.get('GB', '2.5')))
import runpy, ctypes, atexit, time
t0 = time.time()
def peak():
    import ctypes.wintypes as w
    class P(ctypes.Structure):
        _fields_ = [('cb', w.DWORD), ('pf', w.DWORD)] + [(n, ctypes.c_size_t) for n in ('peak_ws', 'ws', 'a', 'b', 'c', 'd', 'commit', 'peak_commit')]
    p = P(); p.cb = ctypes.sizeof(P)
    k = ctypes.WinDLL('kernel32'); k.GetCurrentProcess.restype = w.HANDLE
    f = k.K32GetProcessMemoryInfo; f.argtypes = [w.HANDLE, ctypes.c_void_p, w.DWORD]
    f(k.GetCurrentProcess(), ctypes.byref(p), p.cb)
    print(f'[peak working set {p.peak_ws/1e9:.2f} GB, peak commit {p.peak_commit/1e9:.2f} GB, {time.time()-t0:.0f} s]')
atexit.register(peak)
sys.path.insert(0, 'G:/strehl-work/tb-review-judge'); sys.path.insert(0, r'C:\strehl-scratch\impl\wt\tb-review-judge\scripts')
sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name='__main__')
