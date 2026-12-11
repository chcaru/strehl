"""Copy the product's helper runs (capture kind `test`: the stillness probe's and "Measure this hold"'s runs, the
calibration's test pair) out of D:/StrehlCaptures while they exist, without getting in the product's way: each
file is read through CreateFileW with FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE, so the product's
own removal is never refused by an open handle here. Copies go to C:/strehl-scratch/impl/rig/caps/s2-helper/<run>.
Runs from before START_UNIX are ignored; nothing in D: is written.

    python helpercopy.py START_UNIX STOPFILE
"""
import ctypes
import ctypes.wintypes as wt
import json
import os
import pathlib
import sys
import time

SRC = pathlib.Path('D:/StrehlCaptures')
DST = pathlib.Path('C:/strehl-scratch/impl/rig/caps/s2-helper')
k32 = ctypes.WinDLL('kernel32', use_last_error=True)
k32.CreateFileW.restype = wt.HANDLE
k32.CreateFileW.argtypes = [wt.LPCWSTR, wt.DWORD, wt.DWORD, ctypes.c_void_p, wt.DWORD, wt.DWORD, wt.HANDLE]
k32.ReadFile.argtypes = [wt.HANDLE, ctypes.c_void_p, wt.DWORD, ctypes.POINTER(wt.DWORD), ctypes.c_void_p]
k32.CloseHandle.argtypes = [wt.HANDLE]
GENERIC_READ, SHARE_ALL, OPEN_EXISTING = 0x80000000, 0x7, 3
INVALID = wt.HANDLE(-1).value


def copy_shared(src, dst):
    h = k32.CreateFileW(str(src), GENERIC_READ, SHARE_ALL, None, OPEN_EXISTING, 0, None)
    if h == INVALID or h is None:
        return False
    try:
        buf = ctypes.create_string_buffer(4 << 20)
        n = wt.DWORD()
        tmp = dst.with_name(dst.name + '.part')
        with open(tmp, 'wb') as f:
            while True:
                if not k32.ReadFile(h, buf, len(buf), ctypes.byref(n), None):
                    return False
                if n.value == 0:
                    break
                f.write(buf.raw[:n.value])
        os.replace(tmp, dst)
        return True
    finally:
        k32.CloseHandle(h)


def main():
    start, stopfile = float(sys.argv[1]), pathlib.Path(sys.argv[2])
    done = {}
    log = DST / 'copy-log.jsonl'
    DST.mkdir(parents=True, exist_ok=True)
    while not stopfile.exists():
        for run in SRC.glob('stack-*'):
            try:
                man = json.loads((run / 'manifest.json').read_text())
            except (OSError, ValueError):
                continue
            if man.get('started_unix_ms', 0) / 1000 < start or man.get('capture_kind') != 'test':
                continue
            out = DST / run.name
            out.mkdir(exist_ok=True)
            for f in list(run.iterdir()):
                key = str(f)
                try:
                    size = f.stat().st_size
                except OSError:
                    continue
                if f.suffix == '.straw' and done.get(key) == size:
                    continue
                if f.suffix != '.straw' and f.name not in ('manifest.json', 'events.jsonl', 'result.json', 'transfer-receipts.jsonl'):
                    continue
                if copy_shared(f, out / f.name):
                    done[key] = size
                    with log.open('a') as lf:
                        lf.write(json.dumps({'unix': time.time(), 'run': run.name, 'file': f.name, 'bytes': size}) + '\n')
        time.sleep(0.5)


if __name__ == '__main__':
    main()
