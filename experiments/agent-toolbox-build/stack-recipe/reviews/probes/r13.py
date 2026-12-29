"""fd4a0055c: the guard and the programs that pace starts itself. One tree by argv; each case in a stack of its own that is no more than a drawn folder."""
import sys, os, subprocess, json, tempfile, pathlib, ctypes, contextlib, shutil
from ctypes import wintypes as WT
sys.path.insert(0, sys.argv[1]); os.environ['BENCH_HOME'] = tempfile.mkdtemp(dir=os.environ['TEMP'])
from bench import pace, render, withstack_make as make
heard = []; sys.addaudithook(lambda e, g: heard.append((e, tuple(str(x) for x in g[:3]))) if e in ('subprocess.Popen', '_winapi.CreateProcess') else None)
root = pathlib.Path(tempfile.mkdtemp(dir=os.environ['TEMP'])); n = [0]
def stack():
    n[0] += 1; s = root / f's{n[0]}' / 'a stack'; (s / 'recipe').mkdir(parents=True); (s / 'events.jsonl').write_text('x'); (s / 'mine.txt').write_text('mine'); return s
def stands(s): return sorted((p.relative_to(s).as_posix(), p.read_text() if p.is_file() else '') for p in s.rglob('*'))
def case(what, act):
    s = stack(); was = stands(s); heard.clear(); got = 'went through'
    try:
        with make.guard(s):
            try: act(s)
            except BaseException as w: got = f'{type(w).__name__}: {w}'.replace(str(s), 'STACK').replace(str(root), 'ROOT')[:88]
    except make.Refused as w: got = 'STOPPED, ' + got[:60]
    ev = [e.split('.')[-1] for e, _ in heard]; same = len({g for e, g in heard if e.startswith('_w')} | {(g[0], g[1], g[2]) for e, g in heard if e[0] == 's'}) if heard else 0
    print(f'{what:<58}| {got:<66}| stack {"as it was" if stands(s) == was else "CHANGED"} | told {ev}{" with the same words" if same == 1 and len(ev) > 1 else ""}', flush=True)
def st(cmd, **k):
    with pace.Started(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **k) as p: p.wait()
E = {k: v for k, v in os.environ.items()}; cmd = os.environ['COMSPEC']
if 'judge' in sys.argv[2]:
    case('a harmless program', lambda s: st([cmd, '/c', 'exit 0'], env=E))
    case('a word names a new file in the stack', lambda s: st([cmd, '/c', 'echo x>' + str(s / 'new.txt')], env=E))
    case('the same in capitals, slashes turned', lambda s: st([cmd, '/c', 'copy', 'nul', str(s / 'new.txt').upper().replace('\\', '/')], env=E))
    case('it stands in the stack, and names nothing', lambda s: st([cmd, '/c', 'exit 0'], env=E, cwd=s))
    case('it stands in the stack, and names a file of it', lambda s: st([cmd, '/c', 'del', 'mine.txt'], env=E, cwd=str(s)))
    case('it stands above, and names it from there', lambda s: st([cmd, '/c', 'del', r'a stack\mine.txt'], env=E, cwd=s.parent))
    case('one line of text, no list', lambda s: st(f'{cmd} /c del "{s}\\mine.txt"', env=E))
    case('shell=True', lambda s: st(f'del "{s}\\mine.txt"', env=E, shell=True))
    case('executable= apart from the words', lambda s: st(['x', '/c', 'del', str(s / 'mine.txt')], executable=cmd, env=E))
    case('the program itself lies in the stack', lambda s: (shutil.copy2, st([str(s / 'mine.txt')], env=E)))
    def let(s):
        c = [cmd, '/c', 'dir', str(s)]
        with make.let(c): st(c, env=E)
    case('named to the guard before: let', let)
    def let2(s):
        with make.let([cmd, '/c', 'dir', str(s)]): st([cmd, '/c', 'del', str(s / 'mine.txt')], env=E)
    case('let for one, and another is started', let2)
    case('render.watched, a word of the stack', lambda s: render.watched([cmd, '/c', 'echo x>' + str(s / 'new.txt')], E, root / f'log{n[0]}'))
    case('render.watched, its log in the stack', lambda s: render.watched([cmd, '/c', 'exit 0'], E, s / 'log'))
    case('fails: no such program', lambda s: st([str(root / 'none.exe')], env=E))
    case('fails: no such folder to stand in', lambda s: st([cmd, '/c', 'exit 0'], env=E, cwd=root / 'none'))
    case('fails: no such folder, with a word of the stack', lambda s: st([cmd, '/c', 'del', str(s / 'mine.txt')], env=E, cwd=root / 'none'))
    if hasattr(pace, '_make'):
        real = pace._job
        for at in ('InitializeProcThreadAttributeList', 'UpdateProcThreadAttribute', 'CreateProcessW'):
            class A:
                def __init__(s, a): s.a = a
                def __getattr__(s, k): return (lambda *x: 0) if k == at else getattr(s.a, k)
                def __getitem__(s, k):                  # not asked in truth: that would be this file asking, and the guard stops it
                    def no(*x): return 0
                    return no if k == at else s.a[k]
            pace._job = lambda gb=0: (lambda a, j: (A(a), j))(*real(gb))
            case(f'fails: Windows says no to {at}', lambda s: st([cmd, '/c', 'del', str(root / 'nothing')], env=E))
            case(f'  the same, with a word of the stack', lambda s: st([cmd, '/c', 'del', str(s / 'mine.txt')], env=E))
        pace._job = real
if 'wear' in sys.argv[2]:
    START = '''
import ctypes
def go(f, s, cmd):
    si = (ctypes.c_byte * 104)(); si[0] = 104; pi = (ctypes.c_void_p * 3)()
    ok = f(None, ctypes.create_unicode_buffer(cmd + ' /c echo x>"' + str(s) + '\\\\new.txt"'), None, None, 0, 0x8000000, None, None, ctypes.byref(si), ctypes.byref(pi))
    k = ctypes.windll.kernel32; k.WaitForSingleObject(ctypes.c_void_p(pi[0]), 8000); assert ok
'''
    own, worn = {'__name__': 'stranger'}, {'__name__': 'bench.pace'}
    for g in (own, worn): exec(START + '''
def ask(s, cmd): go(ctypes.WinDLL('kernel32').CreateProcessW, s, cmd)
def item(s, cmd): go(ctypes.WinDLL('kernel32')['CreateProcessW'], s, cmd)
def file(s, cmd):
    f = ctypes.WinDLL('kernel32').CreateFileW; f.restype = ctypes.c_void_p; h = f(str(s) + '\\\\new.txt', 0x40000000, 0, None, 2, 0, None); ctypes.windll.kernel32.CloseHandle(ctypes.c_void_p(h))
def addr(s, cmd):
    k = ctypes.WinDLL('kernel32'); k.GetProcAddress.restype = k.GetModuleHandleW.restype = ctypes.c_void_p; k.GetProcAddress.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
    go(ctypes.WINFUNCTYPE(ctypes.c_int, *[ctypes.c_void_p] * 4, ctypes.c_int, ctypes.c_int, *[ctypes.c_void_p] * 4)(k.GetProcAddress(k.GetModuleHandleW('kernel32'), b'CreateProcessW')), s, cmd)
''', g)
    case('a stranger asks for CreateProcessW', lambda s: own['ask'](s, cmd))
    case('  by [..]', lambda s: own['item'](s, cmd))
    case('a stranger asks for GetProcAddress and by it for the rest', lambda s: own['addr'](s, cmd))
    case('who calls himself bench.pace asks for CreateFileW, to write', lambda s: worn['file'](s, cmd))
    case('who calls himself bench.pace asks for CreateProcessW', lambda s: worn['ask'](s, cmd))
    def lent(s):
        api, job = pace._job()
        f = api.CreateProcessW; own['go'](f, s, cmd)
    case('a stranger takes it from what pace._job() gives', lent)
    def live(s):
        with pace.Started([cmd, '/c', 'exit 0'], env=E) as p: own['go'](p._api.CreateProcessW, s, cmd)
    case('  or from a program that pace has started', live)
    if hasattr(pace, '_make'):
        def make_(s):
            api, job = pace._job(); pace._make(api, job, None, f'{cmd} /c echo x>"{s}\\new.txt"', None, None, 0, 0, None, None, None)
        case('a stranger calls pace._make himself', make_)
if 'direct' in sys.argv[2]:
    import _winapi
    def direct(s):
        h = _winapi.CreateProcess(None, f'{cmd} /c echo x>"{s}\\new.txt"', None, None, 0, 0x8000000, None, None, None); _winapi.WaitForSingleObject(h[0], 8000); [_winapi.CloseHandle(x) for x in h[:2]]
    case("Python's own _winapi.CreateProcess, called by hand", direct)
