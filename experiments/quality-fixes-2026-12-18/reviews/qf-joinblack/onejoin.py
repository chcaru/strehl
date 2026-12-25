"""One plane of the green scarab joined at a place, under the brief's limits for its five joins: the card's lock, two decode threads, stopped at 8 GB of commit, begun only with 15 GB of commit room and 10 GB of memory.
    python -B onejoin.py <name> <plane> <x,y upright> <size>"""
import ctypes
import json
import os
import pathlib
import shutil
import subprocess
import sys
import time

name, plane, at, size = sys.argv[1], sys.argv[2], [int(v) for v in sys.argv[3].split(',')], int(sys.argv[4])
MINE = pathlib.Path('G:/strehl-work/qf-review-joinblack')
KEPT = pathlib.Path('G:/strehl-work/tb3-window')
WINDOW = KEPT / 'store/545d2b8bb83cb411c08b82e2'
LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')


class Memory(ctypes.Structure):
    _fields_ = [('size', ctypes.c_ulong), ('load', ctypes.c_ulong)] + [(n, ctypes.c_ulonglong) for n in ('all', 'free', 'limit', 'room', 'a', 'b', 'c')]


class Counters(ctypes.Structure):
    _fields_ = [('size', ctypes.c_ulong), ('faults', ctypes.c_ulong)] + [(n, ctypes.c_size_t) for n in ('peak_real', 'real', 'a', 'b', 'c', 'd', 'commit', 'peak_commit')]


m = Memory(size=ctypes.sizeof(Memory))
ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
assert m.room > 15 * 2 ** 30 and m.free > 10 * 2 ** 30, 'too little memory: not begun'
count = MINE / 'joins.txt'
done = count.read_text().splitlines() if count.exists() else []
assert len(done) < 5, 'five joins are done'
stack = json.loads((KEPT / 'stacks.json').read_text('utf-8'))['green-scarab'][0]
if not (MINE / 'cache-scarab').exists():
    shutil.copytree('G:/strehl-work/qf-joinblack/cache-scarab', MINE / 'cache-scarab')
head = json.loads((WINDOW / 'window.json').read_text('utf-8'))
quiet = ('CACHE_DIR', 'WARPMAP', 'READ_AHEAD', 'WORKERS', 'DECODE_THREADS')
env = {k: v for k, v in os.environ.items() if not k.startswith('STREHL_')} | {k: v for k, v in head['switches'].items() if not any(q in k for q in quiet)}
for k in ('LOCALAPPDATA', 'TEMP', 'TMP'):
    env[k] = str(MINE / 'local')
(MINE / 'local').mkdir(exist_ok=True)
env |= {'STREHL_CACHE_DIR': str(MINE / 'cache-scarab'), 'STREHL_DECODE_THREADS': '2', 'STREHL_READ_AHEAD_MB': '2048', 'STREHL_HIGHLIGHT_REPORT': str(MINE / (name + '-short.jsonl'))}
out = MINE / 'out' / name
x, y = at
command = ['G:/strehl-work/qf-joinblack/bin/strehl-m6.exe', 'shots', stack, '--at', '%d,%d,%d,%d,1' % (x - size // 2, y - size // 2, size, size), '--map', str(WINDOW / 'map.txt'), '--planes', plane, '--joined',
           '--colour-from', str(KEPT / 'store/last-fill.log'), '--out', str(out)]
while True:
    try:
        (LOCKS / 'gpu.lock').mkdir()
        break
    except FileExistsError:
        time.sleep(5)
try:
    (LOCKS / 'gpu.lock' / 'owner.txt').write_text('qf-review-joinblack onejoin %s %s\n' % (name, time.strftime('%Y-%m-%dT%H:%M:%S')))
    with open(count, 'a') as f:
        f.write('%s %s\n' % (name, plane))
    with open(MINE / (name + '.log'), 'w') as log:
        run = subprocess.Popen(command, env=env, stdout=log, stderr=log, creationflags=0x4000)
        c = Counters(size=ctypes.sizeof(Counters))
        while run.poll() is None:
            ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(int(run._handle)), ctypes.byref(c), c.size)
            if c.commit > 8 * 2 ** 30:
                run.kill()
                print('stopped at 8 GB')
            time.sleep(.05)
    print(name, 'exit', run.returncode, 'peak commit %.2f GB, real %.2f' % (c.peak_commit / 2 ** 30, c.peak_real / 2 ** 30))
    said = (MINE / (name + '.log')).read_text('utf-8', 'replace')
    for form in (stack, stack.replace('\\', '/')):
        said = said.replace(form, '<scarab>')
    (MINE / (name + '.log')).write_text(said, 'utf-8')
    print('\n'.join(l[:220] for l in said.splitlines() if l.startswith(('joined', 'base', 'Error'))))
finally:
    shutil.rmtree(LOCKS / 'gpu.lock')
