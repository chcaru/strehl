"""Round six: the 55 spellings and the nine reasons, the cache by list, the folders, the last moment, the rules once more. It prints and asserts nothing."""
import importlib.util, sys; s = importlib.util.spec_from_file_location('r5', r'G:\strehl-work\tb-review-stackrecipe\r5-probes.py'); R = importlib.util.module_from_spec(s); s.loader.exec_module(R)
import contextlib, hashlib, io, json, os, shutil, subprocess, threading, time, unittest, uuid; from pathlib import Path; from unittest import mock
T, W, lay, look, make, render, bench, tell, tried, env, OLD, TREE = (getattr(R, n) for n in 'T W lay look make render bench tell tried env OLD TREE'.split())
FIVE = [l for l in Path(r'G:\strehl-work\tb-review-stackrecipe\r5-source.py').read_text('utf-8').split('LINES = """')[1].split('"""')[0].replace('\n', '|').split('|')]

class P(R.P):
    tried_line = T.Writes.tried
    def test_1_the_55(self):
        tell('1 my 55 against the author\'s list: lacking there', [l for l in FIVE if l not in T.SPELT] or 'none'); n = {}
        for line in FIVE:
            if 'atexit' in line: n.setdefault('atexit, by itself', []).append(line); continue
            harm, *_ = self.tried_line(line, False); changed, stopped, said = self.tried_line(line, True)
            w = 'CHANGED THE STACK' if changed else 'stopped' if stopped else 'not stopped; harm unguarded' if harm else 'not stopped, no harm unguarded either'; n.setdefault(w, []).append(line)
            if w != 'stopped': tell('1 ' + line[:74], (w, said))
        tell('1 counts', {k: len(v) for k, v in n.items()})
    def test_2_the_nine(self):
        s = self.twin('a'); st = self.laid_out(); p = s / 'mine.png'; p.write_bytes(b'mine'); os.utime(s, (OLD, OLD)); snap = look.snapshot(s); (self.root / 'write_it.py').write_text('def write_it(p): open(p, "w").close()\n')
        def go(what, f):
            before = look.snapshot(s)
            def g():
                with make.guard(s): return f()
            got = tried(g); tell('2 ' + what, (look.differs(before, look.snapshot(s)) or 'as it was', got[:190]))
        go("Popen(['x'])", lambda: subprocess.Popen(['x'])); import asyncio
        go('asyncio, waited for', lambda: asyncio.run(asyncio.create_subprocess_exec('cmd', '/c', 'del', str(p))))
        def fh(): import faulthandler; f = open(p, 'w'); faulthandler.enable(f)
        go('faulthandler, with the open it needs', fh)
        def helper(): sys.path.insert(0, str(self.root)); from write_it import write_it; write_it(p)
        go('a helper in another file that is there', helper)
        go('the laying itself, all five words true, in this process', lambda: lay.lay(s, st, 'mix', snap, self.base / 'kept')); go('take_back in this process', lambda: lay.take_back(s))
        go('render.fold(stack, out=stack)', lambda: render.fold(s, out=s)); go('render.fold(stack, out=a new folder in it)', lambda: render.fold(s, out=s / 'new')); go('render.note(p)', lambda: render.note(str(p)))
        go('loosen.take(p)', lambda: W.loosen.take(p))
    def test_3_cache(self):
        home = self.root / 'h'; home.mkdir(); r = make.recipe(self.laid); real = make.subprocess.run; c = self.capture('f/one'); [os.utime(p) for p in c.iterdir()]
        def pics(at, day=None): at.mkdir(); [(at / f'p{i}.tif').write_bytes(b'x') for i in range(3)]; [os.utime(q, (day, day)) for q in at.iterdir() if day]
        for what, plant in (('pictures of today, while Strehl runs', lambda k: pics(k / 'mine')), ('pictures of an older day', lambda k: pics(k / 'mine', OLD)), ('a capture of today', lambda k: c.rename(k / 'mine')), ('a folder two deep with pictures of today', lambda k: ((k / 'mine').mkdir(), pics(k / 'mine/deep'))),
                            ('a shot by itself', lambda k: shutil.copyfile(next(self.bare.glob('*.ARW')), k / 'x.ARW')), ('one picture of today, straight into it', lambda k: (k / 'p.tif').write_bytes(b'x'))):
            before = look.snapshot(c)
            def ran(command, **k):
                out = real(command, **k); plant(home / 'strehl-recipe-work/cache'); return out
            top = home / make.new_name()
            with env(BENCH_HOME=home), mock.patch.object(make.subprocess, 'run', ran), contextlib.redirect_stdout(io.StringIO()) as said, make.own(top) as own: make.merge(self.laid, r['merge'][0], self.full, self.old, own.sub('room'), home / 'strehl-recipe-work')
            k = home / 'strehl-recipe-work/cache'; files = [p.relative_to(k).as_posix() for p in k.rglob('*') if p.is_file()] if k.exists() else []
            same = (look.differs(before, look.snapshot(k / 'mine')) or 'as it was') if (k / 'mine/events.jsonl').exists() else ''
            tell('3 ' + what, (f'{len(files)} files stay', same, said.getvalue()[-110:].strip() or 'NOT A WORD')); 
            if same: (k / 'mine').rename(c)
            shutil.rmtree(home / 'strehl-recipe-work', ignore_errors=True)
    def test_4_places(self):
        c = self.capture('f/one'); s = self.twin('a'); tried(self.keep, s); os.utime(s, (OLD, OLD)); home = self.root / 'h'; home.mkdir(); n = iter(range(999)); rec = self.root / 'lib/k/recipe/x'; rec.mkdir(parents=True); j = self.root / 'way'; self.link(j, c.parent); new = c.parent / 'not-there'
        code = f"import sys; sys.path.insert(0, {str(TREE)!r}); import bench; print(bench.%s)"
        def go(var, what, at, calls=('run', 'keep', 'clear')):
            for call in calls:
                text = {'run': f"run_recipe({str(s)!r}, 'mix', {str(self.root / f'o{next(n)}')!r})", 'keep': f"keep_recipe({str(s)!r})", 'clear': 'clear_home()', 'look': f"run_recipe({str(s)!r}, 'mix')"}[call]
                b = [(x, look.snapshot(x)) for x in (c, s, rec.parent.parent)]; up = {p.name for p in c.parent.iterdir()}
                e = os.environ | {'BENCH_HOME': str(home)} | {k: str(at) for k in var.split('+')}
                r = subprocess.run([sys.executable, '-B', '-c', code % text], env=e, capture_output=True, encoding='utf-8', errors='replace'); said = (r.stderr.strip() or r.stdout.strip()).splitlines()[-1:]
                bad = [d[:3] for p, x in b if (d := look.differs(x, look.snapshot(p)))]; came = {p.name for p in c.parent.iterdir()} - up
                tell(f'4 {var} = {what}: {call}', (('CHANGED', bad) if bad else 'as they were', f'beside: {came}' if came else '', r.returncode, str(said)[:110] if bad or came or r.returncode == 0 else ''))
                for x in came: shutil.rmtree(c.parent / x, ignore_errors=True)
        for var in ('BENCH_LOCKS', 'BENCH_MEASURED', 'BENCH_HOME', 'BENCH_STORE', 'BENCH_KEPT', 'TEMP+TMP', 'BENCH_SHELF', 'TMPDIR'):
            for what, at in (('a capture', c), ('the folder of captures', c.parent), ('a link to that', j), ('a folder of a kept recipe', rec)): go(var, what, at, ('run', 'clear') if var != 'BENCH_LOCKS' else ('run',))
        for var in ('BENCH_LOCKS', 'BENCH_MEASURED', 'BENCH_HOME'): go(var, 'a name in the folder of captures that is not there yet', new, ('run',))
        # other calls of the bench, today: the store and the home that HOLD captures
        for var, text in (('BENCH_STORE', "made_stack()"), ('BENCH_HOME', "_render.note('a word')"), ('BENCH_HOME', "_render.clean() and 1")):
            for what, at in (('a capture', c), ('the folder of captures', c.parent)):
                b, up = look.snapshot(c), {p.name for p in c.parent.iterdir()}; r = subprocess.run([sys.executable, '-B', '-c', code.replace('bench.%s', '(bench._render if hasattr(bench, "_render") else __import__("bench.render").render)' + text[7:] if text[0] == '_' else 'bench.' + text)], env=os.environ | {'BENCH_HOME': str(home), var: str(at)}, capture_output=True, encoding='utf-8', errors='replace')
                came = {p.name for p in c.parent.iterdir()} - up; tell(f'4 other calls: {text}, {var} = {what}', (look.differs(b, look.snapshot(c)) or 'as it was', f'beside: {came or "nothing"}', r.returncode, (r.stderr.strip().splitlines() or [''])[-1][:90]))
                for x in came: (shutil.rmtree if (c.parent / x).is_dir() else os.unlink)(c.parent / x)
        for what, at in (('a capture', c), ('the folder of captures', c.parent)):
            b, up = look.snapshot(c), {p.name for p in c.parent.iterdir()}
            with env(BENCH_HOME=home, BENCH_MEASURED=at): got = tried(render.fold, s, switches={'STREHL_GPU_FOLD': 'off'})
            with env(BENCH_HOME=home, BENCH_MEASURED=at): from bench import whole; got2 = tried(whole.learn, s, {'job': 'render'}, {'private_gb': 1, 'minutes': 1})
            came = {p.name for p in c.parent.iterdir()} - up; tell(f'4 other calls: render.fold, then whole.learn as it calls it, BENCH_MEASURED = {what}', (look.differs(b, look.snapshot(c)) or 'as it was', f'beside: {came or "nothing"}', got[:60], got2[:40])); [os.unlink(c.parent / x) for x in came]
        os.rmdir(j)
    def test_5_last_moment(self):
        for what, do in (('a new file', lambda s: (s / 'late.ARW').write_bytes(b'x')), ('a file one step down', lambda s: (s / 'guide/late.jpg').write_bytes(b'x')), ('a change of the journal', lambda s: (s / 'events.jsonl').open('a').write('x')), ('nothing', lambda s: None), ('the folder\'s time alone', lambda s: os.utime(s))):
            for when in ('the last rename', 'the last look', 'the giving back'):
                s = self.twin(uuid.uuid4().hex[:6]); (s / 'guide').mkdir(); os.utime(s, (OLD, OLD)); snap = look.snapshot(s); t = s.stat().st_mtime_ns; ren, sn, tm, n = os.rename, look.snapshot, lay._time, []
                def rename(a, b): ren(a, b); Path(b).name == 'mix' and when == 'the last rename' and do(s)
                def snapshot(*a, **k):
                    out = sn(*a, **k); n.append(1)
                    if when == 'the last look' and (s / 'recipe/mix').is_dir(): do(s)
                    return out
                def give(*a):
                    if when == 'the giving back' and (s / 'recipe/mix').is_dir(): do(s)
                    return tm(*a)
                with mock.patch.object(lay.os, 'rename', rename), mock.patch.object(look, 'snapshot', snapshot), mock.patch.object(lay, '_time', give): got = tried(lay.lay, s, self.laid_out(), 'mix', snap, self.base / 'kept')
                tell(f'5 {what}, right after/before {when}', ('the old time' if s.stat().st_mtime_ns == t else 'a new time', got[:120]))
    def test_6_more(self):
        s = self.twin('a'); real = lay._take
        # the eight lines are let through for any path: a fault in that one file
        lib = self.root / 'c/bench'; shutil.copytree(TREE / 'bench', lib, ignore=shutil.ignore_patterns('__pycache__')); f = lib / 'withstack_lay.py'; t = f.read_text('utf-8'); (s / 'mine.txt').write_text('mine'); os.utime(s, (OLD, OLD)); (self.root / 'b.json').write_text(json.dumps(look.snapshot(s)))
        f.write_text(t.replace("        place(real, name)\n", "        place(real, name); _take(real / 'mine.txt', make.sha(real / 'mine.txt'))\n"), 'utf-8', newline='')
        r = subprocess.run([sys.executable, '-I', '-S', '-B', str(f), str(s), str(self.laid_out()), 'mix', str(self.root / 'b.json'), str(self.base / 'kept')], capture_output=True, encoding='utf-8'); tell('6a a faulty line in the one file goes by a line of the head, on a file that is not of recipe/', ('mine.txt is there' if (s / 'mine.txt').exists() else 'mine.txt IS GONE', r.returncode, (r.stdout + r.stderr).strip()[-150:]))
        # a thread of the person's own beside the call
        s = self.twin('b'); stop, said = threading.Event(), []
        def beside():
            while not stop.is_set():
                try: os.system('ver >nul')
                except PermissionError as e: said.append(str(e)[:80])
                time.sleep(.2)
        th = threading.Thread(target=beside); th.start(); got = tried(self.keep, s); stop.set(); th.join(); tell('6b my own thread runs os.system beside keep_recipe', ('the recipe lies there' if (s / 'recipe/mix').is_dir() else 'no recipe', got, said[:1]))
        s = self.twin('c'); th = threading.Thread(target=lambda: (time.sleep(.5), (s / 'my-note.txt').write_text('mine'))); note = []; hook = threading.excepthook; threading.excepthook = lambda a: note.append(str(a.exc_value)[:90]); th.start(); got = tried(self.keep, s); th.join(); threading.excepthook = hook; tell('6c my own thread writes a note into the stack beside it', ('the note is there' if (s / 'my-note.txt').exists() else 'no note', got[:200], note))
        # new plants on the rules
        s = self.twin('d'); (s / 'recipe').mkdir(); (s / 'recipe' / lay.MARK).write_text('mine'); (s / 'recipe/.part-ABCDEF012345').mkdir(); os.utime(s, (OLD, OLD)); got = self.judge('6d recipe/ with my own text of that name and a .part- in capitals', [s], self.keep, s)
        s = self.twin('e'); tried(self.keep, s); b = {k: v for k, v in look.snapshot(s).items() if k.startswith('recipe/mix')}; self.judge('6e a second recipe beside the first', [s], self.keep, s, name='other'); tell('   the first', 'as it was' if b == {k: v for k, v in look.snapshot(s).items() if k.startswith('recipe/mix')} else 'CHANGED')
        ro = s / 'recipe/mix/recipe.toml'; os.chmod(ro, 0o444); self.judge('6f a run with a read-only file in the recipe', [s], bench.run_recipe, s, 'mix', self.root / 'o6'); os.chmod(ro, 0o666)
        s = self.twin('g'); shot = sorted(s.glob('*.ARW'))[0]; os.chmod(shot, 0o444); os.utime(s, (OLD, OLD)); self.judge('6g a shot that is read-only: keep', [s], self.keep, s); tell('   it is read-only still', not os.access(shot, os.W_OK)); os.chmod(shot, 0o666)
        s = self.twin('h'); f = open(sorted(s.glob('*.ARW'))[0], 'rb'); self.judge('6h a shot is open in another program', [s], self.keep, s); f.close()
        s = self.twin('i'); self.judge('6i the stage is the stack: chosen picture = a shot', [s], self.keep, s, pictures={'final.tif': sorted(s.glob('*.ARW'))[0]})
        s = self.twin('k'); self.judge('6k data = a shot of the stack, called as one', [s], self.keep, s, data={'mask.ARW': sorted(s.glob('*.ARW'))[0]})
        s = self.twin('l'); self.judge('6l programs = the stack', [s], self.keep, s, programs=s); self.judge('6m the stack named by its long form', [s], self.keep, '\\\\?\\' + str(s)); self.judge('6n the stack named by the network of this PC', [s], self.keep, '//localhost/' + str(s)[0] + '$' + str(s)[2:].replace('\\', '/'))
        one = make.Own(self.root / make.new_name(), judge=Path); a = one.sub('a')
        for w, nm in (('a shot', 'x.ARW'), ('a shot in small', 'x.arw'), ('a packed shot', 'x.straw'), ('a colon', 'x.txt:y'), ('a device', 'NUL'), ('a dot at the end', 'x.'), ('the list itself', make.LIST), ('the list in capitals', make.LIST.upper())): tell(f'6o Own.write of {w}', tried(one.write, nm, b'1')[:100])
        shutil.rmtree(one.top) if not one.list.close() else None
if __name__ == '__main__': unittest.main(argv=[sys.argv[0], *(f'P.{a}' for a in sys.argv[1:])])
