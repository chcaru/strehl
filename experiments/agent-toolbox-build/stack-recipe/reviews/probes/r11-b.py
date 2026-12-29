"""8981ffc88, with calls: a person's temporary folder full of strange things, clear_home in it, names that collide, and who follows the words in the same program."""
import importlib.util, os, subprocess, sys, json, _winapi, pathlib, shutil, re
from pathlib import Path; from unittest import mock
W = os.environ.get('TREE_OF') or r'C:\strehl-scratch\impl\wt\tb-review-stackrecipe\scripts'
s = importlib.util.spec_from_file_location('ws', W + r'\test-bench-withstack.py'); sys.path.insert(0, W); R = importlib.util.module_from_spec(s); s.loader.exec_module(R)
make, look, bench = R.make, R.look, R.bench
say = lambda a, b: print(f'{a:<78}| {b}', flush=True)
class P(R.Case):
    def temp(self, name):
        t = self.root / name / 'AppData/Local/Temp'; one = R.tree(self.bare, t / 'strehl-old-test'); (t / 'his').mkdir(); (t / 'his/a.txt').write_text('his'); (t / 'loose.txt').write_text('his'); return t
    def as_(self, t, **more): return mock.patch.object(make, '_person', lambda: str(t.parents[2])), mock.patch.dict(os.environ, {'TEMP': str(t), 'TMP': str(t)} | more)
    def test_1_clear_home(self):
        t = self.temp('p1'); a, b = self.as_(t); caps = R.tree(self.bare, self.root / 'caps/one').parent
        name = lambda k: t / f'strehl-recipe-{k * 12}'
        num = lambda f: f'{f.stat().st_dev:x}-{f.stat().st_ino:x} 1'
        # a folder of shots under our name, with a list that is right in all and names what lies there
        R.tree(self.bare, name('a')); (name('a') / 'laid.txt').write_text('\n'.join([num(name('a')), *('f ' + p.name for p in name('a').iterdir()), '']))
        name('b').mkdir(); (name('b') / 'x.txt').write_text('his')                                   # no list
        R.tree(self.bare, name('c') / 'sub'); (name('c') / 'laid.txt').write_text('\n'.join([num(name('c')), 'd sub', *('f sub/' + p.name for p in (name('c') / 'sub').iterdir()), '']))   # shots one step down
        name('d').mkdir(); (name('d') / 'laid.txt').write_text(num(name('d')) + '\nf ../loose.txt\nf ../his/a.txt\n')       # leads out
        _winapi.CreateJunction(str(caps), str(name('e')))                                            # a link to the folder above captures
        name('f').mkdir(); _winapi.CreateJunction(str(caps), str(name('f') / 'way')); (name('f') / 'laid.txt').write_text(num(name('f')) + '\nd way\nd way/one\nf way/one/events.jsonl\nf way/one/made.json\n')
        shutil.copytree(self.base / 'kept', name('g')); (name('g') / 'laid.txt').write_text('1-1 1\nf python/numpy.whl\n')     # the list of another
        with a, b, R.elsewhere():
            with make.own(make.place(t / make.new_name())) as mine: mine.write('a.txt', 'x'); keep = mine.top; shutil.copytree(keep, self.root / 'left')
            real = make.Own(t / ('strehl-recipe-' + '9' * 12)); real.write('q/w.txt', 'x'); real.list.close()       # one truly left
            before = R.listing(t), R.listing(caps); said = R.quiet(bench.clear_home)
        after = R.listing(t), R.listing(caps)
        for n in ('e',): os.rmdir(name(n))
        os.rmdir(name('f') / 'way')
        say('1 clear_home: what is gone', sorted(k for k in before[0] if k not in after[0])); say('1 what is another', [k for k in after[0] if after[0][k] != before[0].get(k)]); say('1 the captures behind the links', 'as they were' if before[1] == after[1] else 'CHANGED')
        for x in said: say('1   said', x[:150])
    def test_2_collide(self):
        t = self.temp('p2'); a, b = self.as_(t, BENCH_HOME=str(t)); n = 'strehl-recipe-' + '7' * 12
        for kind in ('his folder', 'a folder of shots', 'a file', 'a link'):
            at = t / n
            if kind == 'his folder': at.mkdir(); (at / 'x').write_text('his')
            elif kind == 'a file': at.write_text('his')
            elif kind == 'a link': _winapi.CreateJunction(str(t / 'his'), str(at))
            else: R.tree(self.bare, at)
            before = R.listing(t)
            with a, b, mock.patch.object(make, 'new_name', lambda: n):
                try: R.quiet(bench.run_recipe, self.full, 'mix', self.root / f'out-{kind[:9]}'); got = 'TAKEN'
                except Exception as w: got = f'{type(w).__name__}: {w}'[:110]
            say(f'2 our made-up name is there already: {kind}', ('all as it was' if R.listing(t) == before else 'CHANGED', got))
            os.rmdir(at) if kind == 'a link' else at.unlink() if kind == 'a file' else os.rename(at, self.root / f'was-{kind[:9]}')
    def test_3_whole(self):
        t = self.temp('p3'); open(r'G:\strehl-work\tb-review-stackrecipe\r11-person.txt', 'w').write(str(t.parents[2])); a, b = self.as_(t, BENCH_HOME=str(t)); s = self.copy(self.bare); before, was = R.listing(t), look.snapshot(s)
        with a, b:
            R.quiet(self.keep, s); d = look.differs(was, look.snapshot(s)); say('3 keep_recipe, BENCH_HOME and TEMP both that folder: in the stack', sorted({k.split('/')[0] for k in d}))
            say('3   in that folder', {k for k in R.listing(t) if k not in before} or 'nothing new'); say('3   what was there', 'as it was' if all(R.listing(t).get(k, 0) == v for k, v in before.items()) else 'CHANGED')
            R.quiet(bench.run_recipe, s, 'mix', self.root / 'o3'); say('3 run_recipe', (sorted(p.name for p in (self.root / 'o3').iterdir()), {k for k in R.listing(t) if k not in before} or 'nothing new', 'as it was' if all(R.listing(t).get(k, 0) == v for k, v in before.items()) else 'CHANGED'))
            own = t / 'strehl-old-test'; w2 = look.snapshot(own)
            try: R.quiet(self.keep, own); g = 'laid'
            except Exception as w: g = str(w)[:120]
            say('3 a stack that lies in that folder itself: keep_recipe', (g, sorted({k.split('/')[0] for k in look.differs(w2, look.snapshot(own))})))
            for out in (t / 'strehl-old-test/o', t / 'strehl-old-test', t / 'his', t):
                try: R.quiet(bench.run_recipe, self.full, 'mix', out); g = 'TAKEN'
                except Exception as w: g = str(w)[:110]
                say(f'3 run_recipe into {out.relative_to(t.parent).as_posix()}', g)
            for at in ('strehl-old-test/x', 'x/y', 'his/../strehl-old-test/x', '../x', '.'):
                try: make.place(t / at); g = 'TAKEN'
                except make.Refused as w: g = str(w)[:90]
                say(f'3 a working folder at {at}', g)
    def test_4_the_words(self):
        """In the same program: refused, does what the words say, calls again. Without BENCH_STORE too."""
        for store in (True, False):
            caps, empty = R.tree(self.bare, self.root / f'caps4{store}/one').parent, self.root / f'empty{store}'; empty.mkdir(); before = R.listing(caps)
            code = f'''import sys, os; sys.path.insert(0, {W!r}); import bench, tempfile
def go(n):
    try: bench.run_recipe({str(self.full)!r}, "mix", {str(self.root)!r} + "/o4{store}" + n); print("THROUGH", n)
    except Exception as w: print("NO", n, str(w)[:260])
go("1"); os.environ['TEMP'] = os.environ['TMP'] = {str(empty)!r}; go("2"); print("ASKS", tempfile.gettempdir()[-12:])'''
            env = os.environ | {'TEMP': str(caps), 'TMP': str(caps)}; env.pop('TMPDIR', None)
            if not store: env.pop('BENCH_STORE', None)
            r = subprocess.run([sys.executable, '-B', '-c', code], env=env, capture_output=True, encoding='utf-8', errors='replace')
            for l in (r.stdout + r.stderr[-300:]).splitlines():
                if l.startswith(('THROUGH', 'NO', 'ASKS', 'bench:', 'Trace')) or 'Error' in l: say(f'4 BENCH_STORE {"set" if store else "not set"}', l.replace(str(self.root), 'ROOT')[:330])
            say('4   the folder above captures', 'as it was' if R.listing(caps) == before else ('CHANGED', [k for k in R.listing(caps) if k not in before]))
        for n in ('BENCH_HOME', 'BENCH_STORE', 'BENCH_LOCKS', 'BENCH_KEPT', 'BENCH_MEASURED', 'TEMP', 'TMP'):
            with mock.patch.dict(os.environ, {n: str(caps)}):
                try: R.quiet(bench.run_recipe, self.full, 'mix', self.root / 'o5'); g = 'TAKEN'
                except Exception as w: g = str(w)
            say(f'4 {n} above captures: the words', g[:300])
    def test_5_narrow(self):
        t = self.temp('p5'); Path(r'G:\strehl-work\tb-review-stackrecipe\r11-person.txt').write_text(str(t.parents[2])); a, b = self.as_(t); s = self.copy(self.bare); before = R.listing(t)
        with a, b:
            R.quiet(self.keep, s); R.quiet(bench.run_recipe, s, 'mix', self.root / 'o6'); say('5 TEMP alone is that folder: keep and run go through; in it', 'all as it was' if R.listing(t) == before else 'CHANGED')
            for n in ('BENCH_HOME', 'BENCH_KEPT'):
                with mock.patch.dict(os.environ, {n: str(t)}):
                    try: make.rooms(); g = 'TAKEN'
                    except make.Refused as w: g = str(w)[:80]
                    say(f'5 {n} is that folder', g)
        o = R.TEMP / 'out-of-it'; i = R.TEMP / 'in-it'; i.mkdir(); (o / 'deep').mkdir(parents=True); (o / 'x.arw').write_text('his'); (o / 'deep/y.arw').write_text('his'); _winapi.CreateJunction(str(o), str(i / 'way')); (i / 'z.arw').write_text('x')
        R.clear_up(i); say("5 the tests' clean-up beside a link to shots", (sorted(p.name for p in o.rglob('*.arw')), list(i.iterdir())))
if __name__ == '__main__': R.unittest.main(argv=['x'] + [f'P.{n}' for n in dir(P) if n.startswith('test_') and n[5] in (sys.argv[1:] or ['1234'])[0]])
