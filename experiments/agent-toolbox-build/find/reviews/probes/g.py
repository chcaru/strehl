"""Run a script or a folder with a __main__ under memguard, and its children under the same limit too.
Usage: python -B g.py [--gb N] <script or folder> [args...]"""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard  # noqa: E702
import ctypes
import os
import runpy

args = sys.argv[1:]
gb = 2.5
if args[0] == '--gb':
    gb = float(args[1])
    args = args[2:]


def tree_limit(size):
    """A second job round this process AND every program it starts (memguard lets children go free)."""
    k = ctypes.WinDLL('kernel32', use_last_error=True)
    k.CreateJobObjectW.restype = ctypes.c_void_p
    k.GetCurrentProcess.restype = ctypes.c_void_p
    k.SetInformationJobObject.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_uint]
    k.AssignProcessToJobObject.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    buf = (ctypes.c_ubyte * 144)()
    ctypes.c_uint.from_buffer(buf, 16).value = 0x100 | 0x200 | 0x2000     # each, all together, end with me
    ctypes.c_size_t.from_buffer(buf, 112).value = int(size * 2 ** 30)
    ctypes.c_size_t.from_buffer(buf, 120).value = int(size * 2 ** 30)
    job = k.CreateJobObjectW(None, None)
    if not k.SetInformationJobObject(job, 9, buf, 144) or \
            not k.AssignProcessToJobObject(job, k.GetCurrentProcess()):
        raise OSError(ctypes.get_last_error(), 'no limit on the tree')
    tree_limit.job = job


tree_limit(gb)
memguard.limit(gb)
sys.path.pop(0)                                    # the guard's folder must not shadow the product's names
target = os.path.abspath(args[0])
sys.argv = [target] + args[1:]
if os.path.isdir(target):
    sys.path[0] = target
else:
    sys.path[0] = os.path.dirname(target)
runpy.run_path(target, run_name='__main__')
