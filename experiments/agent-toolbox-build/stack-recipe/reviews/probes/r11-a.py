"""The exemption of 8981ffc88: which paths pass for the person's own temporary folder. Only reads; links are made in scratch and unlinked."""
import ctypes, os, subprocess, sys, _winapi, pathlib, shutil, tempfile
from unittest import mock
sys.path.insert(0, r'C:\strehl-scratch\impl\wt\tb-review-stackrecipe\scripts')
from bench import withstack_make as m
say = lambda a, b: print(f'{a:<74}| {b}', flush=True)
def ask(p, person=None):
    with mock.patch.object(m, '_person', (lambda: str(person)) if person else m._person):
        try: e = m._for_everybody(pathlib.Path(m.truly(p)))
        except Exception as w: e = repr(w)[:80]
        try: m.apart(p, 'TEMP'); a = 'taken'
        except (m.Refused, OSError) as w: a = str(w)[:44]
    return f'exempt {e}; apart: {a}'
home = pathlib.Path(m._person()); T = home / 'AppData/Local/Temp'
say('the token names the same home as this session', home == pathlib.Path(os.path.expanduser('~')))
b = ctypes.create_unicode_buffer(600); ctypes.windll.kernel32.GetShortPathNameW(str(T), b, 600)
hide = lambda s: str(s).replace(home.name, 'NAME').replace(home.name.upper(), 'NAME')
if '1' in sys.argv[1]:
    t = str(T)
    for what, p in (('itself', t), ('upper case', t.upper()), ('forward slashes', T.as_posix()), ('a slash behind', t + '\\'), ('a dot behind', t + '.'), ('a step up and back', t + r'\..\Temp'),
                    ('the long form', '\\\\?\\' + t), ('the device form', '\\\\.\\' + t), ('over the network name of this PC', r'\\localhost\C$' + t[2:]), ('the short name', b.value), ('Local', T.parent), ('Temp/strehl-x (not there)', T / 'strehl-x'),
                    ('C:\\', 'C:\\'), ('Users', home.parent), ('the home', home), ('Default\'s Temp', home.parent / 'Default/AppData/Local/Temp'), ('Public', home.parent / 'Public/AppData/Local/Temp'), ('Windows\' Temp', r'C:\Windows\Temp'), ('G:\\', 'G:\\'), ('Temp2', t + '2'), ('a stream name', t + '::$INDEX_ALLOCATION')):
        with mock.patch.object(m, '_shots_in', lambda f: False): say(f'1 {what}', ask(p).split(';')[0])
if '2' in sys.argv[1]:
    for more in ({}, {'USERPROFILE': r'G:\x'}, {'USERPROFILE': ''}, {'HOME': r'G:\x', 'HOMEDRIVE': 'G:', 'HOMEPATH': r'\x', 'LOCALAPPDATA': r'G:\x', 'APPDATA': r'G:\x', 'TEMP': r'G:\x', 'TMP': r'G:\x', 'USERNAME': 'x', 'SYSTEMDRIVE': 'G:', 'ALLUSERSPROFILE': r'G:\x', 'PUBLIC': r'G:\x'}):
        env = {k: v for k, v in (os.environ | more).items()}
        r = subprocess.run([sys.executable, '-B', '-c', f'import sys; sys.path.insert(0, {sys.path[0]!r}); from bench import withstack_make as m; print(m._person())'], env=env, capture_output=True, text=True)
        say(f'2 changed: {", ".join(more) or "nothing"}'[:73], 'the same home' if r.stdout.strip() == str(home) else hide(r.stdout.strip() or r.stderr[-200:]))
if '3' in sys.argv[1]:
    R = pathlib.Path(tempfile.mkdtemp(prefix='ex-', dir=os.environ['TEMP'])); links = []
    J = lambda at, to: (at.parent.mkdir(parents=True, exist_ok=True), _winapi.CreateJunction(str(to), str(at)), links.append(at))
    def shots(at): at.mkdir(parents=True); (at / 'events.jsonl').write_text('x'); return at
    caps = shots(R / 'caps/one').parent
    P = R / 'plain'; shots(P / 'AppData/Local/Temp/old'); say('3 a plain one with a folder of shots', ask(P / 'AppData/Local/Temp', P))
    J(R / 'j1/AppData/Local/Temp', caps); say('3 Temp is a link to the folder above captures', ask(R / 'j1/AppData/Local/Temp', R / 'j1')); say('3   and that folder by its true name', ask(caps, R / 'j1'))
    shots(R / 'real2/Local/Temp/one'); J(R / 'j2/AppData', R / 'real2'); say('3 AppData is a link', ask(R / 'j2/AppData/Local/Temp', R / 'j2')); say('3   by its true name', ask(R / 'real2/Local/Temp', R / 'j2'))
    J(R / 'j3', P); say('3 the home itself is a link', ask(R / 'j3/AppData/Local/Temp', R / 'j3')); say('3   by its true name', ask(P / 'AppData/Local/Temp', R / 'j3'))
    J(R / 'way', P / 'AppData/Local/Temp'); say('3 a link TO it from elsewhere', ask(R / 'way', P)); 
    with mock.patch.object(m, '_person', lambda: str(P)): say('3   what comes back is the true place', m.apart(R / 'way', 'TEMP') == P / 'AppData/Local/Temp')
    J(P / 'AppData/Local/Temp/sub', caps); say('3 a link IN it to the folder above captures', ask(P / 'AppData/Local/Temp/sub', P))
    (P / 'AppData/Local/Temp/runs').mkdir(); shots(P / 'AppData/Local/Temp/runs/one'); say('3 a folder in it that holds a folder of shots', ask(P / 'AppData/Local/Temp/runs', P)); say('3 a folder of shots in it', ask(P / 'AppData/Local/Temp/old', P))
    L = R / 'lost'; shots(L / 'AppData/Local/Temp/old'); f = L / 'AppData/Local/Temp/x.dng'; f.write_text('x'); say('3 a lost shot in Temp itself', ask(f.parent, L)); f.unlink()
    (f.parent / 'recipe').mkdir(); say('3 a folder called recipe in Temp itself', ask(f.parent, L)); (f.parent / 'recipe').rmdir()
    f = L / 'x.arw'; f.write_text('x'); say('3 a lost shot in the home', ask(L / 'AppData/Local/Temp', L)); f.unlink()
    say('3 a home that Windows does not say', ask(P / 'AppData/Local/Temp', '') if False else (lambda: (setattr(m, '_person', lambda: ''), ask(P / 'AppData/Local/Temp')))()[1])
    E = caps / 'empty'; E.mkdir(); say('3 the words followed badly: an empty folder made beside shots', ask(E, P))
    say('3   and one in that folder of shots', ask(caps / 'one/empty', P))
    for p in reversed(links): os.rmdir(p)
    shutil.rmtree(R)
