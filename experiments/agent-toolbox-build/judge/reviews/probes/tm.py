# commit before and after each test of a set: a leak shows as a floor that rises
import sys, unittest, ctypes, ctypes.wintypes as w, importlib.util, os, gc
class P(ctypes.Structure):
    _fields_ = [('cb', w.DWORD), ('pf', w.DWORD)] + [(n, ctypes.c_size_t) for n in ('peak_ws','ws','a','b','c','d','commit','peak_commit')]
def mem():
    p = P(); p.cb = ctypes.sizeof(P); k = ctypes.WinDLL('kernel32'); k.GetCurrentProcess.restype = w.HANDLE
    f = k.K32GetProcessMemoryInfo; f.argtypes = [w.HANDLE, ctypes.c_void_p, w.DWORD]; f(k.GetCurrentProcess(), ctypes.byref(p), p.cb); return p.commit/1e9, p.peak_commit/1e9
spec = importlib.util.spec_from_file_location('ts', sys.argv[1]); T = importlib.util.module_from_spec(spec); sys.modules['ts'] = T; spec.loader.exec_module(T)
class R(unittest.TextTestResult):
    def startTest(self, t): super().startTest(t); self.at = mem()
    def stopTest(self, t):
        super().stopTest(t); n = mem()
        if n[1] > self.at[1] + .05 or n[0] > self.at[0] + .05: print(f'  {t._testMethodName[:60]:<60} commit {self.at[0]:.2f} -> {n[0]:.2f}, peak {self.at[1]:.2f} -> {n[1]:.2f}')
s = unittest.defaultTestLoader.loadTestsFromModule(T)
r = unittest.TextTestRunner(resultclass=R, verbosity=0, stream=open(os.devnull,'w')).run(s)
print('ran', r.testsRun, 'failures', len(r.failures), 'errors', len(r.errors), [str(e[0])[:80]+' '+e[1].strip().splitlines()[-1][:120] for e in r.errors+r.failures], 'commit at end', mem())
