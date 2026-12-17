"""Lane rig, day 8: a sleep, wake or session-end notice to the TEST desktop's own hidden notice window only (session-hold
steps 16 and 17). The window is found by the test desktop's process id (from its session file) and image path, and
by its class `StrehlHoldNotice`; never the receiver's process, nothing broadcast, the PC is never put to sleep, locked,
logged off or shut down. The delivery functions are those of session-hold/e2e-round2.py (copied).

    python d8notice.py sleep                 PBT_APMSUSPEND; thermostat read until Heat 21 (at most 60 s)
    python d8notice.py wake                  PBT_APMRESUMEAUTOMATIC
    python d8notice.py session-end           WM_QUERYENDSESSION, then WM_ENDSESSION(1); thermostat read until Heat 21
    python d8notice.py release-then-end      Release now on the kept row (capture_hold release_now), then 0.5 s after
                                             the desktop's reply the session-end notice as above (step 17)

One JSON line per event, times as local clock with milliseconds.
"""
import ctypes
import ctypes.wintypes as wt
import json
import os
import subprocess
import sys
import time

import desk
import nl

EXE = os.path.normcase(os.path.abspath(os.environ.get('DESK_EXE') or 'DESK_EXE-not-set'))   # night 9: the scratch copy
RECEIVER_PID = 32716

user32 = ctypes.WinDLL('user32', use_last_error=True)
kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
WNDENUMPROC = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
user32.EnumWindows.argtypes = [WNDENUMPROC, wt.LPARAM]
user32.GetWindowThreadProcessId.argtypes = [wt.HWND, ctypes.POINTER(wt.DWORD)]
user32.GetClassNameW.argtypes = [wt.HWND, wt.LPWSTR, ctypes.c_int]
user32.SendMessageTimeoutW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM, wt.UINT, wt.UINT,
                                       ctypes.POINTER(ctypes.c_size_t)]
user32.SendMessageTimeoutW.restype = ctypes.c_ssize_t
kernel32.OpenProcess.restype = wt.HANDLE
kernel32.QueryFullProcessImageNameW.argtypes = [wt.HANDLE, wt.DWORD, wt.LPWSTR, ctypes.POINTER(wt.DWORD)]
WM_QUERYENDSESSION, WM_ENDSESSION, WM_POWERBROADCAST = 0x11, 0x16, 0x218
PBT_APMSUSPEND, PBT_APMRESUMEAUTOMATIC = 0x4, 0x12


def t():
    x = time.time()
    return time.strftime('%H:%M:%S', time.localtime(x)) + '.%03d' % int((x % 1) * 1000)


def out(**kw):
    kw['at'] = t()
    print(json.dumps(kw), flush=True)


def image_of(pid):
    h = kernel32.OpenProcess(0x1000, False, pid)
    if not h:
        return None
    buf = ctypes.create_unicode_buffer(1024)
    n = wt.DWORD(1024)
    ok = kernel32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(n))
    kernel32.CloseHandle(h)
    return os.path.normcase(buf.value) if ok else None


def notice_window(pid):
    if pid == RECEIVER_PID or image_of(pid) != EXE:
        return None
    found = []

    def each(hwnd, _):
        p = wt.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(p))
        if p.value == pid:
            name = ctypes.create_unicode_buffer(64)
            user32.GetClassNameW(hwnd, name, 64)
            if name.value == 'StrehlHoldNotice':
                found.append(hwnd)
        return True
    user32.EnumWindows(WNDENUMPROC(each), 0)
    return found[0] if len(found) == 1 else None


def deliver(hwnd, msg, wparam, lparam=0, timeout_ms=60000):
    t0 = time.perf_counter()
    res = ctypes.c_size_t()
    ok = user32.SendMessageTimeoutW(hwnd, msg, wparam, lparam, 0x0000, timeout_ms, ctypes.byref(res))
    return dict(sent=bool(ok), held_ms=round((time.perf_counter() - t0) * 1000), result=res.value)


def test_pid():
    j = json.loads(open(os.environ['DESK_SESSION'], encoding='utf-8').read())
    pid = j.get('pid') or (j.get('data') or {}).get('pid')
    return int(pid)


def watch_heat(limit=60):
    """Thermostat reads (the appliance) until target 21 is read; returns the first such read."""
    t0 = time.time()
    while time.time() - t0 < limit:
        r = nl.tread('d8notice watch')
        out(step='thermostat', mode=r['mode'], target_c=r['target_c'], state=r['state'], indoor_c=r['indoor_c'],
            read_at=r['local'])
        if r['target_c'] == 21:
            return r
        time.sleep(1)
    return None


def session_end(w):
    out(step='query-send')
    q = deliver(w, WM_QUERYENDSESSION, 0, 0)
    out(step='query-returned', **q)
    e = deliver(w, WM_ENDSESSION, 1, 0)
    out(step='end-returned', **e)


if __name__ == '__main__':
    op = sys.argv[1]
    nl.beat('d8notice ' + op)
    pid = test_pid()
    w = notice_window(pid)
    out(step='window', pid=pid, image_ok=image_of(pid) == EXE, found=bool(w))
    if not w:
        raise SystemExit('no single notice window of the test desktop: nothing sent')
    if op == 'sleep':
        out(step='sleep-send')
        out(step='sleep-returned', **deliver(w, WM_POWERBROADCAST, PBT_APMSUSPEND))
        watch_heat()
    elif op == 'wake':
        out(step='wake-send')
        out(step='wake-returned', **deliver(w, WM_POWERBROADCAST, PBT_APMRESUMEAUTOMATIC))
    elif op == 'session-end':
        session_end(w)
        watch_heat()
    elif op == 'release-then-end':
        out(step='release-press')
        rc, r, err = desk.op('capture_hold', button={'action': 'release_now', 'name': 'Heating'})
        out(step='release-reply', exit=rc, reply=str(r)[:300], err=err[:300])
        time.sleep(0.5)
        session_end(w)
        watch_heat()
    else:
        raise SystemExit(__doc__)
