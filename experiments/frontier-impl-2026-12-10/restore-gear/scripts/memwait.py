"""Lane restore-gear: wait until the machine has at least N GB of free physical memory (default 35), polling every 30 s,
and print the free memory and the CPU load seen at that moment (the host load to state beside a render).

  python memwait.py [GB] [tag]
"""
import ctypes
import subprocess
import sys
import time


class MEMSTAT(ctypes.Structure):
    _fields_ = [('dwLength', ctypes.c_ulong), ('dwMemoryLoad', ctypes.c_ulong), ('ullTotalPhys', ctypes.c_ulonglong),
                ('ullAvailPhys', ctypes.c_ulonglong), ('ullTotalPageFile', ctypes.c_ulonglong),
                ('ullAvailPageFile', ctypes.c_ulonglong), ('ullTotalVirtual', ctypes.c_ulonglong),
                ('ullAvailVirtual', ctypes.c_ulonglong), ('ullAvailExtendedVirtual', ctypes.c_ulonglong)]


def free_gb():
    m = MEMSTAT()
    m.dwLength = ctypes.sizeof(MEMSTAT)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return m.ullAvailPhys / 2 ** 30


def cpu_load():
    try:
        out = subprocess.run(['powershell', '-NoProfile', '-Command',
                              '(Get-CimInstance Win32_Processor | Measure-Object -Property LoadPercentage -Average).Average'],
                             capture_output=True, text=True, timeout=30).stdout.strip()
        return out
    except Exception as e:  # noqa: BLE001
        return 'unread (%s)' % e


need = float(sys.argv[1]) if len(sys.argv) > 1 else 35.0
tag = sys.argv[2] if len(sys.argv) > 2 else ''
while free_gb() < need:
    print('%s waiting: %.1f GB free, need %.0f' % (tag, free_gb(), need), flush=True)
    time.sleep(30)
print('%s %s free %.1f GB, cpu load %s %%' % (time.strftime('%H:%M:%S'), tag, free_gb(), cpu_load()), flush=True)
