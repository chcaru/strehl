"""Where a process of this lane spends its CPU time: every thread's instruction pointer, taken while the thread is stopped for some
microseconds, and counted only if the thread used CPU time since the sample before. No administrator rights; only a child of the caller.
    sample.run(pid, exe path, seconds between rounds) -> Counter of rva (own program) or module name"""
import collections, ctypes as C, time      # noqa: E401
from ctypes import wintypes as W
import psutil
k = C.WinDLL('kernel32', use_last_error=True)
k.OpenThread.restype = W.HANDLE
for f in ('SuspendThread', 'ResumeThread', 'CloseHandle'): getattr(k, f).argtypes = [W.HANDLE]      # noqa: E701
k.GetThreadContext.argtypes = [W.HANDLE, C.c_void_p]
k.QueryThreadCycleTime.argtypes = [W.HANDLE, C.POINTER(C.c_ulonglong)]
RIP, FLAGS, CONTROL = 0xF8, 0x30, 0x100001


def modules(pid):
    out = []
    for m in psutil.Process(pid).memory_maps(grouped=False):
        if m.path.lower().endswith(('.exe', '.dll')):
            a = int(m.addr.split('-')[0], 16)
            out.append((a, a + m.rss, m.path))
    return sorted(out)


def run(pid, exe, every, stop):
    raw = (C.c_byte * (1232 + 16))()
    ctx = (C.addressof(raw) + 15) & ~15
    hs, last, hits, rounds = {}, {}, collections.Counter(), 0
    t_threads = 0
    while not stop():
        if time.time() - t_threads > 1:
            t_threads = time.time()
            try:
                now = {t.id for t in psutil.Process(pid).threads()}
            except psutil.Error:
                break
            for t in now - hs.keys():
                hs[t] = k.OpenThread(0x0002 | 0x0008 | 0x0040, False, t)
            for t in hs.keys() - now:
                k.CloseHandle(hs.pop(t))
        for t, h in hs.items():
            c = C.c_ulonglong()
            if not h or not k.QueryThreadCycleTime(h, C.byref(c)):
                continue
            used = c.value - last.get(t, c.value)
            last[t] = c.value
            if used < 200000:
                continue
            C.c_uint32.from_address(ctx + FLAGS).value = CONTROL
            if k.SuspendThread(h) == 0xFFFFFFFF:
                continue
            ok = k.GetThreadContext(h, ctx)
            k.ResumeThread(h)
            if ok:
                hits[C.c_uint64.from_address(ctx + RIP).value] += used
        rounds += 1
        time.sleep(every)
    for h in hs.values():
        k.CloseHandle(h)
    return hits, rounds
