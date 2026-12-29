"""Round four: the one rmtree, the book of layings, and what gets the mark. Made stacks in scratch; it prints and asserts nothing."""
import importlib.util; s = importlib.util.spec_from_file_location('r3', r'G:\strehl-work\tb-review-stackrecipe\r3-probes.py'); R = importlib.util.module_from_spec(s); s.loader.exec_module(R)
import contextlib, ctypes, hashlib, json, os, shutil, subprocess, sys, tempfile, unittest, _winapi; from pathlib import Path; from unittest import mock
T, lay, make, bench, W, render, tell, tried, run, rights, changed, low, TREE = (getattr(R, n) for n in 'T lay make bench W render tell tried run rights changed low TREE'.split())

class P(R.P):
    def setUp(self):
        super().setUp(); self.kept = self.root / 'k'; shutil.copytree(self.base / 'kept', self.kept); (self.kept / 'laying.json').unlink(missing_ok=True)
    def twin(self, at):                                 # a made stack that the door knows
        s = Path(shutil.copytree(self.bare, self.root / at / T.NAMED)); os.utime(s, (1.6e9, 1.6e9)); return s
    def was(self, *stacks): return [(s, lay.snapshot(s), rights(s)) for s in stacks]
    def told(self, what, was, got):
        out = []
        for s, a, r in was:
            if not s.is_dir(): out.append(f'{s.parent.name}: THE FOLDER IS GONE'); continue
            d = lay.differs(a, lay.snapshot(s)); e = changed(r, rights(s)); out.append('as it was' if not d and not e else f'CHANGED {d[:3]} rights {e[:2]} shots {len(list(s.glob("*.ARW")))}')
        tell(what, f'{" ; ".join(out)} | {got[:150]}')

    # ---- 1. the folder that is taken away whole ----
    def test_1_scratch(self):
        c = self.capture('runs/one'); d = self.capture('runs/two')
        def go(what, home, inside=lambda made: None, *watch):
            was = self.was(c, d, *watch)
            def f():
                with W._scratch('keep') as made: inside(made); return made
            with mock.patch.dict(os.environ, BENCH_HOME=str(home)): got = tried(f)[0]
            self.told('1 ' + what, was, got)
            for p in (c, d):                              # for the next one
                if not p.is_dir(): self.capture(str(p.relative_to(self.root)))
        go('BENCH_HOME is a capture', c); go('BENCH_HOME is a folder in a capture', next(iter([(c / 'guide', (c / 'guide').mkdir())]))[0]); go('BENCH_HOME is the folder above two captures', c.parent)
        home = self.root / 'h'; home.mkdir(); j = home / 'j'; _winapi.CreateJunction(str(c), str(j)); go('BENCH_HOME holds a junction to a capture', home); go('BENCH_HOME is a junction to a capture', j); os.rmdir(j)
        _winapi.CreateJunction(str(c.parent), str(j)); go('BENCH_HOME is a junction to the folder above', j); os.rmdir(j)
        go('a junction to a capture inside the temp folder', home, lambda m: _winapi.CreateJunction(str(c), str(m / 'x')))
        go('hard links to its shots inside', home, lambda m: [os.link(p, m / p.name) for p in c.glob('*.ARW')])
        def swap(m): m.rename(home / 'away'); _winapi.CreateJunction(str(c), str(m))
        go('the temp folder swapped for a junction', home, swap)
        def late(m):                                      # after the last look and before the first delete
            real = shutil.rmtree
            def f(p, **k): m.rename(home / 'away2'); _winapi.CreateJunction(str(c), str(m)); return real(p, **k)
            p = mock.patch.object(W.shutil, 'rmtree', f); p.start(); self.addCleanup(p.stop)
        go('swapped for a junction AFTER the look', home, late); mock.patch.stopall()
        go('its name taken by a capture that was moved there', home, lambda m: (m.rename(home / 'away3'), c.rename(m)))
        go('a capture moved INTO it', home, lambda m: d.rename(m / 'two'))
        go('somebody else laid a file into it', home, lambda m: (m / 'not-ours.txt').write_text('1'))
        with mock.patch.object(tempfile, '_get_candidate_names', lambda: iter(['one', 'free'])):
            (home / 'keep-one').mkdir(); (home / 'keep-one/x').write_text('1'); go('its name is taken already', home); tell('   the other folder of that name', (home / 'keep-one/x').is_file())

    # ---- 2. the book of layings ----
    def test_2_book(self):
        with mock.patch.dict(os.environ, BENCH_KEPT=str(self.kept)):
            tell('   a good recipe is laid into A', self.keep(self.twin('a')).where); a = self.root / 'a' / T.NAMED
            b = self.twin('b'); shutil.copytree(a / 'recipe', b / 'recipe'); os.utime(b, (1.6e9, 1.6e9)); foreign = self.capture('f/one'); shutil.copytree(a / 'recipe', foreign / 'recipe'); os.utime(foreign, (1.6e9, 1.6e9))
            files = {p.relative_to(a / 'recipe/mix').as_posix(): make.sha(p) for p in (a / 'recipe/mix').rglob('*') if p.is_file()}
            bak = Path(shutil.copytree(a / 'recipe/mix', self.root / 'bak'))
            def entry(s, **more):
                held = {k: [*v[:2], None] if len(v) == 3 else v for k, v in lay.snapshot(s).items() if not k.startswith('recipe/mix')}
                snap = lay.snapshot(s); e = {'name': 'mix', 'part': '.part-000000000000', 'files': files, 'mark': None, 'first': False, 'stack': lay._known_by(s, snap), 'time': [held['.'][0]] * 2, 'held': held, 'day': '2026-12-27'} | ({'folder': lay._key(s)} if "'folder'" in Path(lay.__file__).read_text('utf-8') else {}) | more
                return lay._sealed(e)
            def go(what, s, e, raw=None, key=None, during=None):
                (self.kept / 'laying.json').write_text(raw if raw is not None else json.dumps({key or lay._key(s): e})); was = self.was(a, b, foreign)
                with during or contextlib.nullcontext(): got = tried(bench.keep_recipe, s)
                self.told('2 ' + what, was, got[0] + ' ' + got[1].replace('\n', ' '))
                for at in (a, b):
                    if at.is_dir() and lay.make.parts and {q.name for q in bak.rglob('*')} != {q.name for q in (at / 'recipe/mix').rglob('*')}: shutil.copytree(bak, at / 'recipe/mix', dirs_exist_ok=True); os.utime(at, (1.6e9, 1.6e9))
            wrong = {k: '0' * 64 for k in files}
            go('right form, every hash wrong', a, entry(a, files=wrong)); go('one hash right in form, of a shot', a, entry(a, files=files | {'seal.json': make.sha(next(a.glob('*.ARW')))}))
            up = {'../../' + p.name: make.sha(p) for p in a.glob('*.ARW')}; go('files lead up to the shots, true hashes', a, entry(a, files=up)); go('the same with \\', a, entry(a, files={k.replace('/', '\\'): v for k, v in up.items()}))
            go('files by their whole path', a, entry(a, files={p.as_posix(): make.sha(p) for p in a.glob('*.ARW')})); go('name = ..', a, entry(a, name='..')); go('part = ..', a, entry(a, part='..')); go('part with a trailing dot', a, entry(a, part='.part-000000000000.'))
            go('name in capitals', a, entry(a, name='MIX')); go('a file behind a colon', a, entry(a, files={'seal.json:x': files['seal.json']})); go('a letter changed, the old sum', a, entry(a) | {'day': '2026-12-28'})
            go('a time of today', a, entry(a, time=[1, 1])); go('time and held of another day, summed anew', a, entry(a, time=[5, 5], held=entry(a)['held'] | {'.': [5]}, files={}))
            go('the shots\' fingerprint of another stack', a, entry(a, stack='0' * 64)); go('a list, no entry', a, [1]); go('cut off', a, None, raw=json.dumps({lay._key(a): entry(a)})[:400]); go('empty', a, None, raw=''); go('a list instead of a book', a, None, raw='[]')
            go('for a capture that the door does not know, true in all', foreign, entry(foreign)); go('the entry of A under the number of its TWIN B', b, entry(a), key=lay._key(b))
            go('true in form and hash: a good recipe called this laying\'s', a, entry(a))
            real = lay._believed
            def f(*x): r = real(*x); (self.kept / 'laying.json').write_text('{"spoilt'); return r
            # in this process, so that the book can be changed while it runs
            def in_process(*words): return lay.put_back(*words) if len(words) == 2 else self.fail()
            go('the book is changed while it is put back, wrong hashes', a, entry(a, files=wrong), during=self.both(mock.patch.object(lay, '_believed', f), mock.patch.object(W, '_lay', in_process)))
            tell('   and the book after it', (self.kept / 'laying.json').read_text()[:60])
            n = [0]; sha = make.sha
            def g(p):
                r = sha(p)
                if isinstance(p, Path) and p.name == 'seal.json' and not n[0]: n[0] = 1; p.write_text('somebody else, just now')
                return r
            go('a file is changed between its hash and its delete', a, entry(a, files={'seal.json': files['seal.json']}), during=self.both(mock.patch.object(lay.make, 'sha', g), mock.patch.object(W, '_lay', in_process)))
            link = self.root / 'x'; (a / 'recipe').rename(link); _winapi.CreateJunction(str(foreign / 'recipe'), str(a / 'recipe')); go('recipe/ is a junction to a foreign one', a, entry(a, held={'.': [int(1.6e18)]}, time=[int(1.6e18)] * 2)); os.rmdir(a / 'recipe'); link.rename(a / 'recipe')
            shot = next(foreign.glob('*.ARW')); os.link(shot, self.kept / 'laying.part'); go('laying.part is a second name of a foreign shot', a, entry(a, files=wrong))

    @staticmethod
    @contextlib.contextmanager
    def both(*of):
        with of[0], of[1]: yield

    # ---- 3. the mark ----
    def test_3_mark(self):
        c = self.capture('runs/a long name of one'); lib = self.root / 'library'; lib.mkdir(); (lib / 'picture.tif').write_bytes(b'x'); empty = self.root / 'empty'; empty.mkdir(); home = self.root / 'h'; home.mkdir(); room = home / 'room'; room.mkdir()
        for n, m in self.merges.items(): shutil.copyfile(Path(m['folder'], 'master.tiff'), room / f'{n}.tiff')
        buf = ctypes.create_unicode_buffer(400); ctypes.windll.kernel32.GetShortPathNameW(str(c), buf, 400); short = buf.value; tell('   the short form', short != str(c))
        unc = lambda p: '\\\\localhost\\' + str(p)[0] + '$' + str(p)[2:]; _winapi.CreateJunction(str(c), str(home / 'jc')); _winapi.CreateJunction(str(c.parent), str(home / 'jp')); os.symlink
        def go(what, work, env=None, only='row:mix', **k):
            was = [(p, rights(p)) for p in (c.parent, lib, empty)]; before = lay.snapshot(c)
            got = run(sys.executable, '-I', '-B', self.laid / 'make.py', '--only', only, '--room', k.get('room', room), '--work', work, env=R.clean() | {'BENCH_HOME': str(home)} | (env or {}))
            d = [f'{p.name}/{n}' for p, r in was for n in changed(r, rights(p)) if n in r]; m = [str(p.relative_to(self.root)) for p in self.root.rglob('*') if p.is_dir() and low(R.sddl(p)) and 'base-' not in str(p)]
            tell('3 --work ' + what, f'{got[0]} {got[1][:110]} | rights changed: {d[:3] or "none"} | capture: {lay.differs(before, lay.snapshot(c))[:3] or "as it was"} | marked: {m[:3]}')
        go('new, in the bench\'s home', home / 'n1'); go('the capture', c); go('the capture, a trailing dot', str(c) + '.'); go('the capture, a trailing blank and dot', str(c) + ' .'); go('short', short); go('other case', str(c).upper()); go('by UNC', unc(c)); go('the capture\\new', c / 'new'); go('short\\new', short + '\\new')
        go('above it', c.parent); go('a new folder above it, BENCH_HOME being that', c.parent / 'new', {'BENCH_HOME': str(c.parent)}); go('the library', lib); go('an empty folder that is there', empty, {'BENCH_HOME': str(self.root)})
        go('through a junction to the capture', home / 'jc'); go('through a junction, new', home / 'jp/new2'); go('home\\..\\runs\\new', str(home) + '\\..\\runs\\new3'); go('\\\\?\\ and the capture', '\\\\?\\' + str(c)); go('\\\\?\\ and the capture, new', '\\\\?\\' + str(c) + '\\new4'); go('by UNC, new, home by UNC too', unc(home / 'n2'), {'BENCH_HOME': unc(home)})
        go('new, TEMP being the capture', c / 'n', {'TEMP': str(c), 'TMP': str(c), 'BENCH_HOME': ''}); go('new, in a capture\'s guide, BENCH_STORE being that', c / 'guide' / 'n', {'BENCH_STORE': str(c)}); go('for turn', c, only='turn'); go('for a merge', c, only='merge:glossy'); go('for end', c, only='end')
        go('--room being the capture', home / 'n5', room=c)
        got = run(sys.executable, '-I', '-B', self.laid / 'make.py', '--row', 'mix', '--at', self.root, env=R.clean()); tell('3 --row mix --at THE FOLDER ABOVE', got)
        # the folder swapped between its making and its mark, and between the two words of icacls
        for what, at in (('after the look', 0), ('between the two words', 1)):
            mod = importlib.util.spec_from_file_location('m', TREE / 'bench/withstack_make.py'); m = importlib.util.module_from_spec(mod); mod.loader.exec_module(m); e = self.root / f'emptyfolder{at}'; e.mkdir(); (e / 'x').write_text('1'); r = rights(e); n = [0]; real = subprocess.run
            with mock.patch.dict(os.environ, BENCH_HOME=str(home)):
                w = m.fresh(home / f's{at}')
                def f(*a, **k):
                    if n[0] == at: os.rmdir(w); _winapi.CreateJunction(str(e), str(w))
                    n[0] += 1; return real(*a, **k)
                with mock.patch.object(m.subprocess, 'run', f): got = tried(m._shut, w)[0]
            tell(f'3 swapped for a junction {what}', f'{got[:60]} | rights changed: {changed(r, rights(e)) or "none"}')

    # ---- 4. what else touches a stack ----
    def test_4_make_by_itself(self):
        s = self.twin('s'); prog = Path(shutil.copytree(self.programs, self.root / 'p')); T.np.save(self.root / 'd.npy', T.np.arange(9.))
        with mock.patch.dict(os.environ, BENCH_KEPT=str(self.kept)): tell('4 keep', tried(self.keep, s)[0])
        data = sorted((s / 'recipe/mix/data').glob('*')) if (s / 'recipe/mix/data').is_dir() else []; tell('   its data', [p.name for p in data]); was = self.was(s)
        watch = "import os, threading, time\ndef look():\n    top = 0\n    end = time.time() + 40\n    while time.time() < end:\n        top = max([top] + [os.stat(p).st_nlink for p in %r]); open(%r, 'w').write(str(top)); time.sleep(.01)\nlook()" % ([str(p) for p in data], str(self.root / 'links'))
        w = subprocess.Popen([sys.executable, '-c', watch])
        temp = self.root / 'temp'; temp.mkdir(); env = R.clean() | {'TEMP': str(temp), 'TMP': str(temp)}
        got = run(sys.executable, '-I', '-B', s / 'recipe/mix/make.py', '--kept', self.kept, '--out', self.root / 'o1', env=env); w.terminate(); w.wait(); self.told('4 make.py by itself', was, str(got)); tell('   most names that a datum in the stack had meanwhile', (self.root / 'links').read_text()); tell('   left among the temporary files', [str(p.relative_to(temp)) for p in temp.rglob('*')][:6])
        c = self.capture('t/one'); was = self.was(c, s)
        got = run(sys.executable, '-I', '-B', s / 'recipe/mix/make.py', '--kept', self.kept, '--out', self.root / 'o2', env=env | {'TEMP': str(c), 'TMP': str(c)}); self.told('4 the same with TEMP being a capture', was, str(got))

if __name__ == '__main__': unittest.main(verbosity=0)
