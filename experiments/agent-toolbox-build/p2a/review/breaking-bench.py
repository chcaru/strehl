"""The reviewer's tries at the history through the bench: BENCH_HISTORY names a built strehl-history.

    python -B breaking-bench.py [<a strehl-history whose settings have one slider more>]

Every photograph is a made one in a scratch folder. It prints what came; nothing is asserted."""
import ctypes
import importlib.util
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import time

ROOT = pathlib.Path(__file__).resolve().parents[4]
spec = importlib.util.spec_from_file_location('th', ROOT / 'scripts/test-history.py')
th = importlib.util.module_from_spec(spec)
spec.loader.exec_module(th)
h = th.h


def now(S):
    return h._ask(th.Photograph(S.folder, 'looker'), 'begin')['settings']['global']


def hold_lock(path, die):
    """Take the lock as Rust's File::lock does, say so, and then be killed or wait."""
    import msvcrt
    from ctypes import wintypes

    class Overlapped(ctypes.Structure):
        _fields_ = [('a', ctypes.c_void_p), ('b', ctypes.c_void_p), ('c', ctypes.c_uint64), ('d', wintypes.HANDLE)]
    f = open(path, 'r+b')
    k = ctypes.WinDLL('kernel32', use_last_error=True)
    k.LockFileEx.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p]
    ok = k.LockFileEx(msvcrt.get_osfhandle(f.fileno()), 2, 0, 0xffffffff, 0xffffffff, ctypes.byref(Overlapped()))
    print('locked' if ok else f'no {ctypes.get_last_error()}', flush=True)
    time.sleep(float(die))
    os._exit(9)                                      # as a program that dies: nothing is let go by hand


if len(sys.argv) > 1 and sys.argv[1] == 'lock':
    hold_lock(*sys.argv[2:])
if len(sys.argv) > 1 and sys.argv[1] == 'many':
    folder, name, slider = sys.argv[2:]
    S = th.Photograph(folder, name)
    for i in range(500):
        h.record(S, {slider: i % 90 + 1})
    sys.exit()

with tempfile.TemporaryDirectory() as room:
    print('1. The person moves a slider and the agent is not told; the agent then only keeps a version, or tries something')
    for what in ('nothing between', 'keep', 'tried', 'undo of its own', 'S.history()'):
        folder = pathlib.Path(room) / what.replace(' ', '-').replace('.', '').replace('()', '')
        folder.mkdir()
        S = th.Photograph(folder, 'night agent')
        h.record(S, {'contrast': 5})
        th.slide(S, exposure=0.5)
        said = {'nothing between': lambda: '', 'keep': lambda: h.keep(S, 'so far'),
                'tried': lambda: h.tried(S, {'x': 1}, name='x'), 'undo of its own': lambda: h.undo(S),
                'S.history()': lambda: 'the list was read, the person\'s step in it'}[what]()
        if what == 'S.history()':
            S.history()
        got = h.record(S, {'exposure': 0.8})
        print(f'   {what}: told {str(said)!r}; then exposure {now(S)["exposure"]}, set aside: {got.aside is not None}, '
              f'unseen {got.unseen}')

    print('2. A line in the middle is damaged: what does the bench hand out?')
    folder = pathlib.Path(room) / 'damaged'
    folder.mkdir()
    S = th.Photograph(folder, 'a')
    for i in range(1, 6):
        h.record(S, {'contrast': i})
    text = S.file.read_text('utf-8').splitlines()
    text[3] = text[3][:50]
    S.file.write_text('\n'.join(text) + '\n', 'utf-8')
    T = th.Photograph(folder, 'b')
    try:
        settings, beyond = h.offered(T)
        print(f'   offered(S): contrast {settings["global"]["contrast"]} (it was 5), beyond {beyond}, and not a word more')
    except h.Refused as e:
        print('   offered(S) refused:', e)
    print('   S.steps():', [(r.n, r.says) for r in T.steps()])
    try:
        h.record(T, {'tint': 1})
    except h.Refused as e:
        print('   record refused:', str(e)[:160])

    print('3. A program that dies while it holds the lock')
    S = th.Photograph(pathlib.Path(room) / 'keep', 'a')
    holder = subprocess.Popen([sys.executable, '-B', __file__, 'lock', str(S.file), '3'], stdout=subprocess.PIPE, text=True)
    print('   the holder:', holder.stdout.readline().strip())
    t = time.time()
    h.record(S, {'tint': 3})
    print(f'   the next step came {time.time() - t:.1f} s later (the holder died after 3), exit {holder.wait()}')
    holder = subprocess.Popen([sys.executable, '-B', __file__, 'lock', str(S.file), '30'], stdout=subprocess.PIPE, text=True)
    holder.stdout.readline()
    t = time.time()
    try:
        h.record(S, {'tint': 4})
    except h.Refused as e:
        print(f'   one that lives on: after {time.time() - t:.1f} s: {str(e)[:120]}')
    holder.kill()

    print('4. Two programs, 500 steps each')
    folder = pathlib.Path(room) / 'many'
    folder.mkdir()
    S = th.Photograph(folder, 'a')
    two = [subprocess.Popen([sys.executable, '-B', __file__, 'many', str(folder), n, s])
           for n, s in (('one', 'contrast'), ('two', 'shadows'))]
    print('   exits', [p.wait() for p in two])
    lines = [json.loads(x) for x in S.file.read_text('utf-8').splitlines()]
    print('   lines', len(lines), 'numbers in order', [x['n'] for x in lines] == list(range(len(lines))),
          'by', {n: sum(x['by']['name'] == n for x in lines) for n in ('one', 'two')})

    if len(sys.argv) > 1:
        print('5. A build with one slider more')
        folder = pathlib.Path(room) / 'newer'
        folder.mkdir()
        S = th.Photograph(folder, 'a')
        h.record(S, {'contrast': 5})
        h.keep(S, 'deep')
        old = os.environ['BENCH_HISTORY']
        os.environ['BENCH_HISTORY'] = sys.argv[1]
        ask = {'call': 'version', 'name': 'deep', 'edits': h._edits(S)}
        run = subprocess.run([sys.argv[1]], input=json.dumps(ask), capture_output=True, text=True, encoding='utf-8')
        print('   the newer one opens "deep":', run.stdout[:200])
        T = th.Photograph(folder, 'b')
        print('   and makes a step with it:', h.record(T, {'clarity': 0.5} if False else {'contrast': 6}))
        whole = h._stands(T)
        whole['global']['clarity'] = 0.5
        print('   and one of the new slider:', h._ask(T, 'step', settings=whole)['done'])
        os.environ['BENCH_HISTORY'] = old
        try:
            print('   the older one then:', now(S))
        except h.Refused as e:
            print('   the older one then, on every call:', str(e)[:200])
