"""python limited.py GB SET ...: a set in a job of Windows that may ask for so many GB in all, it and what it starts. The PC is left as it is."""
import ctypes, subprocess, sys
from ctypes import wintypes as W
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/tb-review-wholejobs3/scripts/bench'); import pace
class L(ctypes.Structure):
    _fields_ = [('times', ctypes.c_int64 * 2), ('flags', W.DWORD), ('sets', ctypes.c_size_t * 2), ('programs', W.DWORD), ('affinity', ctypes.c_size_t), ('priority', W.DWORD), ('scheduling', W.DWORD), ('io', ctypes.c_uint64 * 6), ('memory', ctypes.c_size_t * 4)]
s = pace.Started([sys.executable, '-B', *sys.argv[2:]], stdout=sys.stdout, stderr=subprocess.STDOUT)
l = L(flags=0x2000 | 0x200); l.memory[1] = int(float(sys.argv[1]) * 2 ** 30)
assert s._api.SetInformationJobObject(s._job, 9, ctypes.byref(l), ctypes.sizeof(l))
with s as p: sys.exit(p.wait())
