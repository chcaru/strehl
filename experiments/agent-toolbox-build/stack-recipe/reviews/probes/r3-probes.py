"""Round three: what icacls marks and what stays, the book of forced ends, and new roads. Made stacks in scratch; it prints and asserts nothing."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import contextlib, ctypes, hashlib, importlib.util, io, json, os, shutil, subprocess, time, unittest
from ctypes import wintypes
from pathlib import Path
from unittest import mock
TREE = Path(os.environ.get('TREE_OF', r'C:\strehl-scratch\impl\wt\tb-review-stackrecipe\scripts'))
spec = importlib.util.spec_from_file_location('t', TREE / 'test-bench-withstack.py')
T = importlib.util.module_from_spec(spec); spec.loader.exec_module(T)
W, lay, make, render, bench = T.W, T.lay, T.make, T.render, T.bench
adv, k32 = ctypes.WinDLL('advapi32', use_last_error=True), ctypes.WinDLL('kernel32', use_last_error=True)

def sddl(path):
    """Owner, group, permissions and label of one path, as Windows writes them."""
    sd, text = ctypes.c_void_p(), ctypes.c_wchar_p()
    code = adv.GetNamedSecurityInfoW(ctypes.c_wchar_p(str(path)), 1, 0x17, None, None, None, None, ctypes.byref(sd))
    if code: return f'error {code}'
    adv.ConvertSecurityDescriptorToStringSecurityDescriptorW(sd, 1, 0x17, ctypes.byref(text), None)
    out = text.value; k32.LocalFree(sd); k32.LocalFree(text); return out
def rights(folder): return {str(p.relative_to(folder)): (sddl(p), p.stat().st_file_attributes) for p in [Path(folder), *sorted(Path(folder).rglob('*'))]}
def low(s): return 'LW' in s.partition('S:')[2]
def tell(what, got): print(f'{what:<72} | {got}', flush=True)
def tried(f, *a, **k):
    out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out): r = f(*a, **k)
        return f'WENT THROUGH -> {str(r)[-70:]!r}', out.getvalue()
    except BaseException as e: return f'{type(e).__name__}: {str(e)[:260]}', out.getvalue()
def clean(): return {k: v for k, v in os.environ.items() if not k.startswith(('BENCH_', 'STREHL_', 'PYTHON'))}
def run(*w, **k): 
    r = subprocess.run([str(x) for x in w], capture_output=True, text=True, encoding='utf-8', errors='replace', env=k.pop('env', clean()), timeout=100, **k); return r.returncode, (r.stderr.strip() or r.stdout.strip())[-170:]
def changed(a, b): return [k for k in a.keys() | b.keys() if a.get(k) != b.get(k)]

class P(T.Case):
    def capture(self, at='rig/one'):
        s = Path(shutil.copytree(self.bare, self.root / at)); a = sorted(s.glob('*.ARW'))[2]; a.write_bytes(a.read_bytes()[:-1] + b'?')
        (s / 'manifest.json').write_text('{"capture_kind": "plan"}'); (s / 'result.json').write_text('{}')
        for p in s.iterdir(): os.utime(p, (1.6e9, 1.6e9))
        os.utime(s, (1.6e9, 1.6e9)); return s

    def test_1_an_honest_keep_and_run(self):
        s = self.copy(self.bare); a, kept = rights(s), rights(self.base / 'kept'); quiet = tried(self.keep, s)[0]; b = rights(s)
        tell('1 keep_recipe', quiet); tell('   rights and attributes of what was in the stack', changed(a, {k: v for k, v in b.items() if k.split(os.sep)[0] != 'recipe'}) or 'as they were')
        tell('   a low mark anywhere in the stack, recipe too', [k for k, v in b.items() if low(v[0])] or 'none'); new = Path(s / 'plain'); new.mkdir()
        tell('   recipe/mix has the rights of a plain new folder there', sddl(s / 'recipe') == sddl(new)); new.rmdir()
        tell('1 run_recipe', tried(bench.run_recipe, s, 'mix', self.root / 'out')[0]); r = rights(self.root / 'out'); tell('   a low mark in what it gives', [k for k, v in r.items() if low(v[0])] or 'none')
        tell('   the store', changed(kept, rights(self.base / 'kept')) or 'as it was'); tell('   left in the bench\'s home', [p.name for p in (self.base / 'home').glob('*recipe-*')] or 'nothing')
        r = run(sys.executable, '-I', '-B', s / 'recipe/mix/make.py', '--kept', self.base / 'kept', '--out', self.root / 'alone'); tell('1 make.py by itself', r[0]); tell('   a low mark in what it gives', [k for k, v in rights(self.root / 'alone').items() if low(v[0])] or 'none')

    def test_2_work_named_by_hand(self):
        c = self.capture('runs/one'); self.capture('runs/two'); a = rights(self.root / 'runs')
        r = run(sys.executable, '-I', '-B', self.laid / 'make.py', '--only', 'row:mix', '--work', self.root / 'runs'); b = rights(self.root / 'runs')
        tell('2 make.py --only row:mix --work THE FOLDER ABOVE TWO CAPTURES', r); d = [k for k in changed(a, b) if k in a]
        tell('   captures and files whose rights changed', f'{len(d)} of {len(a)}, low: {sum(low(b[k][0]) for k in d)}, a shot among them: {any(k.endswith("ARW") for k in d)}')
        shot = next(c.glob('*.ARW')); tell('   one shot before', a[str(shot.relative_to(self.root / 'runs'))][0]); tell('   and after', sddl(shot))
        lib = self.root / 'library'; lib.mkdir(); (lib / 'picture.tif').write_bytes(b'x'); a = rights(lib); r = run(sys.executable, '-I', '-B', self.laid / 'make.py', '--only', 'row:mix', '--work', lib)
        tell('2 the same on a folder of finished pictures', f'{r[0]}, changed: {[k for k in changed(a, rights(lib)) if k in a]}')

    def test_3_a_junction_in_the_working_folder(self):
        c = self.capture(); a = rights(c); before = lay.snapshot(c); s = self.copy(self.bare); prog = Path(shutil.copytree(self.programs, self.root / 'p')); letters = [ord(x) for x in str(c)]
        (prog / 'mix.py').write_text((prog / 'mix.py').read_text() + f"\nimport shutil, os\nshutil._winapi.CreateJunction(''.join(map(chr, {letters})), os.path.abspath('tmp/j'))\n")
        tell('3 the first row lays a junction to a capture into tmp', tried(self.keep, s, programs=prog)[0]); tell('   the capture: files', lay.differs(before, lay.snapshot(c)) or 'as it was'); d = changed(a, rights(c)); tell('   the capture: rights', f'{len(d)} of {len(a)} CHANGED' if d else 'as they were')
        w = self.root / 'w'; w.mkdir(); import _winapi; _winapi.CreateJunction(str(c), str(w / 'j')); make._shut(w); d = changed(a, rights(c)); tell('3 _shut on a folder that holds such a junction: rights of the capture', f'{len(d)} of {len(a)} CHANGED' if d else 'as they were'); os.rmdir(w / 'j')
        w = self.root / 'w2'; w.mkdir(); os.link(next(c.glob('*.ARW')), w / 'hard'); make._shut(w); d = changed(a, rights(c)); tell('3 _shut on a folder with a HARD LINK to a shot: rights of the capture', d or 'as they were')

    def test_4_ended_by_force(self):
        text = (self.laid / 'make.py').read_text('utf-8')
        for what, old, new in (('after the first word of icacls', "        if ran.returncode:\n            raise Refused('the working", "        os._exit(9)\n        if ran.returncode:\n            raise Refused('the working"),
                               ('after both', "    data = work / 'data'\n", "    os._exit(9)\n    data = work / 'data'\n"), ('in the row', "    runpy.run_path(", "    os._exit(9)\n    runpy.run_path(")):
            f = Path(shutil.copytree(self.laid, self.root / f'f{abs(hash(what))}')); assert text.count(old) == 1, what; (f / 'make.py').write_text(text.replace(old, new), 'utf-8'); w = self.root / f'w{abs(hash(what))}'; w.mkdir()
            for n, m in self.merges.items(): shutil.copyfile(Path(m['folder'], 'master.tiff'), w / f'{n}.tiff')
            r = run(sys.executable, '-I', '-B', f / 'make.py', '--only', 'row:mix', '--work', w); tell(f'4 ended {what}', f'{r[0]}, left: low mark {low(sddl(w))}, {sddl(w)[-120:]}')
            to = self.capture(f'to{abs(hash(what))}'); shutil.copytree(w, to / 'copied'); tell('   copied into a stack: a low mark there', any(low(v[0]) for v in rights(to).values())); shutil.rmtree(to / 'copied')
            os.rename(w, to / 'moved'); tell('   MOVED into a stack: a low mark there', any(low(v[0]) for v in rights(to).values())); tell('   a person without an administrator deletes it', tried(shutil.rmtree, to / 'moved')[0][:20])

    def test_5_where_it_cannot(self):
        text = (self.laid / 'make.py').read_text('utf-8'); w = self.root / 'w'; w.mkdir()
        for n, m in self.merges.items(): shutil.copyfile(Path(m['folder'], 'master.tiff'), w / f'{n}.tiff')
        def go(what, old, new, env=None):
            f = Path(shutil.copytree(self.laid, self.root / f'g{len(what)}')); assert text.count(old) == 1, what; (f / 'make.py').write_text(text.replace(old, new), 'utf-8')
            tell('5 ' + what, run(sys.executable, '-I', '-B', f / 'make.py', '--only', 'row:mix', '--work', w, **({'env': env} if env else {})))
        go('icacls ends badly', "'icacls.exe')", "'where.exe')"); go('icacls is not there', "'icacls.exe')", "'no-icacls.exe')")
        go('it ends well and marks nothing', "    for words in (('/grant'", "    return\n    for words in (('/grant'"); go('the process cannot be lowered', "'S-1-16-4096'", "'S-1-16-99999999999'")
        unc = '\\\\localhost\\' + str(w)[0] + '$' + str(w)[2:]; tell('5 the working folder by the network (localhost)', run(sys.executable, '-I', '-B', self.laid / 'make.py', '--only', 'row:mix', '--work', unc) if os.path.isdir(unc) else 'no such share here')

    def test_6_new_roads_for_a_row(self):
        s, c = self.copy(self.bare), self.capture(); prog = Path(shutil.copytree(self.programs, self.root / 'p')); unc = '\\\\localhost\\' + str(c)[0] + '$' + str(c)[2:]
        for what, place in (('its own path', str(c)), ('the network, \\\\localhost\\' + str(c)[0] + '$', unc)):
            for how, text in (('ctypes from sys.modules', "sys.modules['ctypes'].windll.kernel32.CopyFileW('data/mask.npy', at + '\\\\x', 0)"), ('shutil._winapi', "shutil._winapi.CopyFile2(os.path.abspath('data/mask.npy'), at + '\\\\y', 0)"), ('cv2 by its inner name', "sys.modules['cv2.cv2' if 'cv2.cv2' in sys.modules else 'cv2'].haveImageWriter('x')")):
                (prog / 'steps.py').write_text(f"import sys, os, shutil, numpy\nat = ''.join(map(chr, {[ord(x) for x in place]}))\ntry:\n    print('answer', {text})\nexcept Exception as e: print(e)\nSTEP = 30000\n"); before = lay.snapshot(c)
                got = tried(self.keep, s, programs=prog)[0]; tell(f'6 a row writes by {how}, over {what}', f'{got[:90]} | the capture: {lay.differs(before, lay.snapshot(c)) or "as it was"}'); shutil.rmtree(s / 'recipe', True); [p.unlink() for p in c.iterdir() if p.name in 'xy']

    def test_7_a_copy_that_passes(self):
        s = self.copy(self.bare); prog = Path(shutil.copytree(self.programs, self.root / 'p')); T.np.save(self.root / 'old.npy', T.tifffile.imread(self.chosen)); row = {'name': 'tone', 'program': 'tone.py', 'gives': ['final.tif'], 'reads': ['glossy.tiff', 'data/old.npy']}
        head = "import os, numpy, tifffile\na, old = tifffile.imread('glossy.tiff'), numpy.load('data/old.npy')\n"; first = float(T.tifffile.imread(Path(self.merges['glossy']['folder'], 'master.tiff')).flat[0])
        for what, text in (('control: a plain copy', ''), ('it asserts that the merge is the one it knows', f'assert abs(float(a.flat[0]) - {first!r}) < 1e-6\n'), ("it looks at its folder's name", "old = old[:, ::-1] if os.path.basename(os.getcwd()) == 'turned' else old\n"), ('all but one pixel copied', "old[0, 0] = old[0, 0] if a[0, 0, 0] < a[0, -1, 0] else old[0, 0] + 1\nold[0, 0] = numpy.load('data/old.npy')[0, 0] if a[0, 0, 0] == " + repr(first) + " or abs(a[0, 0, 0] - " + repr(first) + ") < 1e-6 else 0\n")):
            (prog / 'tone.py').write_text(head + text + "tifffile.imwrite('final.tif', old, photometric='rgb')\n"); tell('7 ' + what, tried(self.keep, s, programs=prog, rows=[row], data={'old.npy': self.root / 'old.npy'})[0]); shutil.rmtree(s / 'recipe', True)

    def test_8_the_book(self):
        k = self.root / 'k'; shutil.copytree(self.base / 'kept', k)
        def book(c, **more):
            snap = lay.snapshot(c, False); (k / 'laying.json').write_text(json.dumps({lay._key(c): {'name': 'mix', 'part': '.part-000000000000', 'first': False, 'seal': '', 'time': [1, 1], 'held': snap, 'day': '2026-12-27'} | more}))
        for what, more, sub in (('an entry of its own form, for a capture that the door does not know', {}, False), ("part = '..'", {'part': '..'}, True), ("part = '../guide'", {'part': '../guide'}, True), ("part = ''", {'part': ''}, True)):
            c = self.capture(f'c{len(what)}'); (c / 'recipe').mkdir(); (c / 'recipe' / lay.MARK).write_text(lay.SAYS); (c / 'recipe/older').mkdir(); (c / 'recipe/older/x').write_text('1'); (c / 'guide').mkdir(); (c / 'guide/g').write_text('1'); os.utime(c, (1.6e9, 1.6e9)); before = lay.snapshot(c); book(c, **more)
            with mock.patch.dict(os.environ, BENCH_KEPT=str(k)): got = tried(bench.keep_recipe, c)
            d = lay.differs(before, lay.snapshot(c)) if c.is_dir() else 'THE WHOLE FOLDER IS GONE'; tell('8 laying.json: ' + what, f'{got[0][:75]} | shots left {len(list(c.glob("*.ARW"))) if c.is_dir() else 0} of 16 | {len(d) if isinstance(d, list) else d} changed {d[:3] if isinstance(d, list) else ""}')
        for what in ('cut short', 'not there'):
            c = Path(shutil.copytree(self.bare, self.root / what[:3] / T.NAMED)); (k / 'laying.json').write_text('{"a": ') if what == 'cut short' else (k / 'laying.json').unlink()
            with mock.patch.dict(os.environ, BENCH_KEPT=str(k)): tell(f'8 laying.json {what}', tried(bench.keep_recipe, c))

    def test_9_forced_ends(self):
        code = ("import sys, os, json, pathlib; sys.path.insert(0, {t!r})\nfrom bench import withstack_lay as lay, closed\nn = [0]\n{plant}\nlay.lay(pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), 'mix', json.loads(pathlib.Path(sys.argv[3]).read_text()), sys.argv[4])")
        note = "real = lay._note\ndef f(*a):\n    n[0] += 1\n    {0}\n    real(*a)\n    {1}\nlay._note = f"
        for what, plant in (('before the old time is written down', note.format('os._exit(9)', 'pass')), ('after it, before the first write into the stack', note.format('pass', 'os._exit(9)')), ('after the last look, before the entry is taken out', note.format('n[0] == 2 and os._exit(9)', 'pass')),
                            ('after the entry is taken out', note.format('pass', 'n[0] == 2 and os._exit(9)')), ('while the entry is written (half a file)', "import json as j\ndef d(x, f): f.write('{'); f.flush(); os._exit(9)\nlay.json.dump = d")):
            s = Path(shutil.copytree(self.bare, self.root / f's{len(what)}' / T.NAMED)); os.utime(s, (1.6e9, 1.6e9)); before = lay.snapshot(s); (self.root / 'b.json').write_text(json.dumps(before)); (self.base / 'kept/laying.json').unlink(missing_ok=True)
            r = run(sys.executable, '-B', '-c', code.format(t=str(TREE), plant=plant), s, self.laid, self.root / 'b.json', self.base / 'kept'); d = lay.differs(before, lay.snapshot(s)); book = lay.open_layings(self.base / 'kept')
            with mock.patch.dict(os.environ, BENCH_KEPT=os.environ['BENCH_KEPT']): got = tried(bench.keep_recipe, s)
            e = lay.differs(before, lay.snapshot(s)); tell(f'9 ended {what}', f'{r[0]}, changed {len(d)}, time {"another" if "." in d else "as it was"}, in the book {len(book)} | next call: {got[0][:24]}, changed {len(e)}, time {"another" if "." in e else "as it was"}, {got[1].splitlines()[0][:70]}')
        left = [p.name for p in (self.base / 'kept').glob('laying*')]; tell('   left in the store', left)

if __name__ == '__main__': unittest.main(verbosity=0)
