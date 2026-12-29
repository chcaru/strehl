"""Round eight: every end of the retry, in made stacks; what laid() says and asks; how long a person waits. argv: the test numbers. TREE_OF names another tree."""
import importlib.util, sys; s = importlib.util.spec_from_file_location('r7', r'G:\strehl-work\tb-review-stackrecipe\r7-lay.py'); Q = importlib.util.module_from_spec(s); s.loader.exec_module(Q)
import ast, os, time, threading, subprocess, json, _winapi
from pathlib import Path
from unittest import mock
R, lay, look, tell, tried, stands = Q.R, Q.lay, Q.look, Q.tell, Q.tried, Q.stands
ERR = lambda a, n: OSError(13, 'Access is denied', str(a), n)
HEARD = []
def hook(e, a):
    if HEARD and (e == 'open' or e.startswith(('os.', 'shutil.', '_winapi', 'subprocess'))): HEARD.append((e, [str(x)[-24:] for x in a[:3]]))
class P(Q.P):
    def tidy(self, what, s, before, got):
        d = look.differs(before, look.snapshot(s)); tell(what, (stands(s), 'ALL AS IT WAS, time too' if not d else 'time old' if '.' not in d else 'TIME NEW', got[:260])); return d
    def end(self, name, which, act, first_time=True):
        s = self.twin(name); before = look.snapshot(s); real, n = os.rename, []
        def ren(a, b):
            if Path(b).name != which: return real(a, b)
            n.append(time.monotonic()); return act(len(n), a, b, real)
        with mock.patch.object(os, 'rename', ren): got = self.go(s)
        return s, before, got, n
    def test_1_ends(self):
        for which in (lay.MARK, 'mix'):
            for code in (5, 32):
                def never(k, a, b, real): raise ERR(a, code)
                s, b, got, n = self.end(f'a{which[0]}{code}', which, never); self.tidy(f'1 {which}: refused for ever with {code}; {len(n)} tries, the last began at {n[-1] - n[0]:.2f} s', s, b, got)
            def slow(k, a, b, real): time.sleep(2.6 if k == 1 else .1); raise ERR(a, 5)
            s, b, got, n = self.end(f'b{which[0]}', which, slow); self.tidy(f'1 {which}: the clock runs out inside a slow refusal; {len(n)} tries', s, b, got)
            def slowgood(k, a, b, real):
                if k == 1: time.sleep(2.6); raise ERR(a, 5)
                return real(a, b)
            s, b, got, n = self.end(f'c{which[0]}', which, slowgood); self.tidy(f'1 {which}: the same and the reader has gone; {len(n)} tries', s, b, got)
            for third in (112, 1117, 19, 183, 3):
                def other(k, a, b, real): raise ERR(a, 5 if k < 3 else third)
                s, b, got, n = self.end(f'd{which[0]}{third}', which, other); self.tidy(f'1 {which}: two refusals, then error {third}; {len(n)} tries', s, b, got)
            def key(k, a, b, real):
                if k < 3: raise ERR(a, 5)
                raise KeyboardInterrupt
            s, b, got, n = self.end(f'e{which[0]}', which, key); self.tidy(f'1 {which}: two refusals, then Ctrl+C; {len(n)} tries', s, b, got)
    def test_2_killed(self):
        """The true laying in its own process, a reader in this one who holds; the process is ended by its own handle while it tries."""
        for which in (lay.MARK, 'mix'):
            s = self.twin('k' + which[0]); before = look.snapshot(s); stage = self.laid_out(); f = self.root / f'before-{which[0]}.json'; f.write_text(json.dumps(before))
            if which == 'mix': pass
            p = subprocess.Popen([sys.executable, '-I', '-S', str(R.TREE / 'bench/withstack_lay.py'), str(s), str(stage), 'mix', str(f), str(self.base / 'kept')], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            held, t = [], time.monotonic()
            while not held and time.monotonic() - t < 60 and p.poll() is None:
                for m in s.glob('recipe/.part-*/' + (lay.MARK if which == lay.MARK else 'recipe.toml')):
                    try: held.append(_winapi.CreateFile(str(m), 0x80000000, 1 if which == lay.MARK else 7, 0, 3, 0, 0))
                    except OSError: pass
            if which == 'mix':
                while not (s / 'recipe' / lay.MARK).exists() and p.poll() is None: time.sleep(.001)
            else:
                while len(list(s.glob('recipe/.part-*/*'))) < 15 and p.poll() is None: time.sleep(.001)
            time.sleep(.6); alive = p.poll() is None; p.kill(); p.communicate(); [_winapi.CloseHandle(h) for h in held]
            self.tidy(f'2 killed while it tries {which} (it ran still: {alive})', s, before, ''); self.tidy('     then take_back', s, before, tried(lay.take_back, s)); self.tidy('     then the same again', s, before, self.go(s))
    def test_3_what_it_says(self):
        """Is it laid, and what does the refusal say? A folder of somebody else at the name, by five ways; and done but called refused."""
        def comes(kind, code=None, at_try=2):
            def act(k, a, b, real):
                if k < at_try: raise ERR(a, 5)
                if not Path(b).exists():
                    Path(b).mkdir()
                    if kind == 'full': (Path(b) / 'his.txt').write_bytes(b'his')
                    if kind == 'like it': [(Path(b) / p.name).write_bytes(p.read_bytes()) for p in Path(a).iterdir()]
                if code: raise ERR(a, code)
                return real(a, b)
            return act
        for kind in ('empty', 'full', 'like it'):
            for t in (1, 2):
                s, b, got, n = self.end(f'a{kind[0]}{t}', 'mix', comes(kind, None, t)); self.tidy(f'3 NOT LAID: his {kind} folder comes to the name before try {t}', s, b, got)
        s, b, got, n = self.end('b', 'mix', comes('full', 5, 1)); self.tidy('3 NOT LAID: his folder there and Windows says 5 for ever', s, b, got)
        s = self.twin('c'); before = look.snapshot(s); real = lay._new
        def new(to, src, wrote):
            if len(wrote) == 4: (s / 'recipe/mix').mkdir(); raise OSError(28, 'no room', str(to), 112)
            return real(to, src, wrote)
        with mock.patch.object(lay, '_new', new): got = self.go(s)
        self.tidy('3 NOT LAID: the disk is full while it writes, and his folder came to the name', s, before, got)
        for code in (5, 32):
            def done(k, a, b, real):
                real(a, b); raise ERR(a, code)
            s, b, got, n = self.end(f'd{code}', 'mix', done); self.tidy(f'3 LAID: done but called {code}; {len(n)} tries', s, b, got)
        def donelast(k, a, b, real):
            if k == 1: time.sleep(2.1); raise ERR(a, 5)
            real(a, b); raise ERR(a, 5)
        s, b, got, n = self.end('e', 'mix', donelast); self.tidy(f'3 LAID: done by the LAST try and called refused; {len(n)} tries', s, b, got)
    def test_4_laid_only_reads(self):
        s = self.twin('a'); self.go(s); at = s / 'recipe/mix'; wrote = {p.name: R.make.sha(p) for p in at.iterdir()}; b = look.snapshot(s); sys.addaudithook(hook)
        for what, part, to, w in (('whole', at.with_name('.part-0'), at, wrote), ('a name too few', at.with_name('.part-0'), at, dict(list(wrote.items())[1:])), ('other bytes', at.with_name('.part-0'), at, dict.fromkeys(wrote, '0')),
                                  ('part there', at, at, wrote), ('nothing there', at.with_name('.part-0'), at.with_name('no'), wrote), ('a file there', at.with_name('.part-0'), at / 'recipe.toml', wrote), ('none written', at.with_name('.part-0'), at, {})):
            HEARD[:] = [1]; got = look.laid(part, to, w); h = HEARD[1:]; HEARD.clear()
            tell(f'4 laid(): {what}', ({e for e, _ in h}, 'opened to', {a[1] for e, a in h if e == 'open'}, 'stack', look.differs(b, look.snapshot(s)) or 'as it was', got[-90:]))
        src = (R.TREE / 'bench/withstack_look.py').read_text('utf-8'); tell('4 calls in withstack_look.py', sorted({ast.unparse(c.func) for c in ast.walk(ast.parse(src)) if isinstance(c, ast.Call)}))
        src = (R.TREE / 'bench/withstack_lay.py').read_text('utf-8'); T = ('mkdir', 'open', 'rename', 'unlink', 'rmdir', 'utime', 'replace', 'write', 'write_text', 'write_bytes', 'touch', 'link', 'symlink_to', 'remove', 'chmod', 'copy', 'copyfile', 'move', 'rmtree', 'makedirs', 'truncate', 'fsync', 'run', 'Popen', 'system', 'print')
        tell('4 calls in withstack_lay.py that could touch', [(c.lineno, ast.unparse(c)[:46]) for c in ast.walk(ast.parse(src)) if isinstance(c, ast.Call) and ast.unparse(c.func).split('.')[-1] in T])
    def test_5_how_long(self):
        """A reader who never lets go, the true clock and the true Windows: the seconds of each laying and of each try."""
        for which, share in ((lay.MARK, 1), ('mix', 1), ('mix', 7)):
            took, tries, one, bad = [], [], [], 0
            for i in range(int(os.environ.get('TIMES', '25'))):
                s = self.twin(f'{which[0]}{share}-{i}'); before = look.snapshot(s); real, held, k = os.rename, [], []
                def ren(a, b):
                    if Path(b).name == which:
                        if not held: held.append(_winapi.CreateFile(str(a if Path(a).is_file() else Path(a) / 'recipe.toml'), 0x80000000, share, 0, 3, 0, 0))
                        t = time.monotonic()
                        try: return real(a, b)
                        finally: k.append(time.monotonic() - t)
                    return real(a, b)
                pat, w = lay._patiently, []
                def timed(step):
                    t = time.monotonic()
                    try: return pat(step)
                    finally: w.append(time.monotonic() - t)
                t = time.monotonic()
                with mock.patch.object(os, 'rename', ren), mock.patch.object(lay, '_patiently', timed): got = self.go(s)
                took.append((time.monotonic() - t, max(w))); tries.append(len(k)); one.append(max(k)); _winapi.CloseHandle(held[0])
                if (s / 'recipe').exists(): lay.take_back(s)
                bad += bool(look.differs(before, look.snapshot(s))) or 'PermissionError' not in got
                R.shutil.rmtree(s.parent)
            tell(f'5 a reader for ever, {which}, share {share}: {len(took)} layings', f'whole laying {min(a for a, _ in took):.1f} to {max(a for a, _ in took):.1f} s; the retry {min(b for _, b in took):.2f} to {max(b for _, b in took):.2f} s; tries {min(tries)} to {max(tries)}; the slowest single refusal {max(one):.2f} s; not as it was afterwards: {bad}')
if __name__ == '__main__': R.unittest.main(argv=['x'] + [f'P.{n}' for n in dir(P) if n.startswith('test_') and n[5] in sys.argv[1] and n in P.__dict__])
