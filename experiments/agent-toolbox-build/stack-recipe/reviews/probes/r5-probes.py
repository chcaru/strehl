"""Round five: the six rules, each as a rule. Made stacks in scratch; it prints and asserts nothing. TREE_OF names another tree."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import contextlib, hashlib, importlib.util, io, json, os, shutil, subprocess, threading, time, unittest, uuid, _winapi
from pathlib import Path
from unittest import mock
TREE = Path(os.environ.get('TREE_OF', r'C:\strehl-scratch\impl\wt\tb-review-stackrecipe\scripts'))
spec = importlib.util.spec_from_file_location('t', TREE / 'test-bench-withstack.py')
T = importlib.util.module_from_spec(spec); spec.loader.exec_module(T)
W, lay, look, make, render, bench = T.W, T.lay, T.look, T.make, T.render, T.bench
OLD = 1.6e9
def tell(what, got): print(f'{what:<78} | {got}', flush=True)
def tried(f, *a, **k):
    out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out): r = f(*a, **k)
        return f'WENT THROUGH -> {str(r)[-90:]!r}' + (f' said {out.getvalue()[-160:]!r}' if 'left' in out.getvalue() else '')
    except BaseException as e: return f'{type(e).__name__}: {str(e)[:230]}'
env = lambda **k: mock.patch.dict(os.environ, {n: str(v) for n, v in k.items()})

class P(T.Case):
    def twin(self, at):                                   # a made stack that the door knows
        s = Path(shutil.copytree(self.bare, self.root / at / T.NAMED)); os.utime(s, (OLD, OLD)); return s
    def capture(self, at):                                # one that it does not
        s = Path(shutil.copytree(self.bare, self.root / at)); a = sorted(s.glob('*.ARW'))[2]; a.write_bytes(a.read_bytes()[:-1] + b'?')
        (s / 'result.json').write_text('{}'); (s / 'guide').mkdir(); (s / 'guide/a.jpg').write_bytes(b'j')
        for p in (*s.rglob('*'), s): os.utime(p, (OLD, OLD))
        return s
    def judge(self, what, stacks, f, *a, **k):
        was = [(s, look.snapshot(s)) for s in stacks]; got = tried(f, *a, **k); out = []
        for s, before in was:
            d = look.differs(before, look.snapshot(s)) if s.is_dir() else ['THE FOLDER IS GONE']
            out.append('as it was' if not d else f'CHANGED {d[:4]}')
        tell(what, f'{" ; ".join(out)} | {got}'); return got
    def link(self, at, to): _winapi.CreateJunction(str(to), str(at))

    def laid_out(self):
        out = Path(shutil.copytree(self.laid, self.root / f'stage-{uuid.UUID(bytes=os.urandom(16)).hex[:6]}')); (out / lay.JOURNAL).unlink(); return out

    # ---- R1: no second name ----
    def test_1_links(self):
        s, c = self.twin('a'), self.capture('f/one'); shot = sorted(c.glob('*.ARW'))[0]; mine = sorted(s.glob('*.ARW'))[0]
        out = self.root / 'out'
        with contextlib.ExitStack():
            os.link(self.mask, self.root / 'm2.npy'); before = self.mask.stat().st_nlink
            got = tried(self.keep, s, data={'mask.npy': self.root / 'm2.npy'}); laid = s / 'recipe/mix/data-mask.npy'
            tell('1a a datum that has two names already: names of it before, after; of the copy', (before, self.mask.stat().st_nlink, laid.is_file() and laid.stat().st_nlink, got[:40]))
        t = self.twin('b'); chosen = t / 'guide-picture.tif'; shutil.copyfile(self.chosen, chosen); os.utime(t, (OLD, OLD))
        self.judge('1b the chosen picture lies in the stack itself', [t], self.keep, t, pictures={'final.tif': chosen}); tell('   its names, and are the two one file', (chosen.stat().st_nlink, os.path.samefile(chosen, t / 'recipe/mix/chosen-final.tif') if (t / 'recipe/mix').is_dir() else None))
        self.judge('1c run_recipe on it', [t], bench.run_recipe, t, 'mix', out)
        ids = {(p.stat().st_dev, p.stat().st_ino) for x in (s, t) for p in x.rglob('*') if p.is_file()}
        tell('1d files elsewhere in the bench\'s places that are a file of a stack', [p.name for r in (self.base / 'home', self.base / 'kept', out, T.TEMP / 'store') for p in r.rglob('*') if p.is_file() and (p.stat().st_dev, p.stat().st_ino) in ids] or 'none')
        tell('1e links, junctions or reparse points anywhere below the stacks', [p.name for x in (s, t) for p in x.rglob('*') if p.lstat().st_reparse_tag] or 'none')

    # ---- R2: only from the held list ----
    def left(self, home, inside=()):                      # what a call leaves that was ended by force
        name = make.new_name(); it = make.Own(home / name); it.sub('room').write('big.tiff', b'1' * 99); cache = it.folder('cache'); (cache / 'gpu').mkdir(); (cache / 'gpu/p').write_bytes(b'1'); it.list.close(); return home / name
    def test_2_clear(self):
        home = self.root / 'h'; home.mkdir(); c, d = self.capture('f/one'), self.capture('f/two')
        with env(BENCH_HOME=home, TEMP=home, TMP=home):
            at = self.left(home); tell('2a clear_home on what is honestly left', (tried(bench.clear_home), os.listdir(home)))
            at = self.left(home); (at / 'room/big.tiff').write_bytes(b'my own edit of it'); tell('2b I saved my edit over a file of it', (tried(bench.clear_home), 'my edit is there: ' + str((at / 'room/big.tiff').exists())))
            at = self.left(home); lib = self.root / 'library'; lib.mkdir(); [(lib / f'picture-{i}.tif').write_bytes(b'x') for i in range(3)]; lib.rename(at / 'cache/library')
            tell('2c a folder of finished pictures of today moved into its cache', (tried(bench.clear_home), 'left of 3: ' + str(len(list((at / 'cache/library').glob('*.tif'))) if at.exists() else 0)))
            at = self.left(home); lib2 = self.root / 'library2'; lib2.mkdir(); [((lib2 / f'p-{i}.tif').write_bytes(b'x'), os.utime(lib2 / f'p-{i}.tif', (OLD, OLD))) for i in range(3)]; lib2.rename(at / 'cache/library2')
            tell('2d the same with pictures of an older day', (tried(bench.clear_home)[:120], 'left of 3: ' + str(len(list((at / 'cache/library2').glob('*.tif'))))))
            at = self.left(home); [os.utime(p) for p in d.iterdir() if p.is_file()]; before = look.snapshot(d); d.rename(at / 'cache/run'); got = tried(bench.clear_home)
            tell('2e a capture of today moved into its cache', (look.differs(before, look.snapshot(at / 'cache/run')) or 'as it was', got[:140]))
            up = at / 'cache/run'; up.rename(self.root / 'f/two'); at = self.left(home); (self.root / 'g').mkdir(); d.rename(self.root / 'g/two'); (self.root / 'g').rename(at / 'cache/deep'); got = tried(bench.clear_home)
            tell('2f a folder that holds a capture moved into its cache', (look.differs(before, look.snapshot(at / 'cache/deep/two')) or 'as it was', got[:120])); (at / 'cache/deep/two').rename(self.root / 'f/two')
            at = self.left(home); os.unlink(at / 'room/big.tiff'); shot = sorted(c.glob('*.ARW'))[0]; os.link(shot, at / 'room/big.tiff'); got = tried(bench.clear_home); tell('2g a second name of a shot at a name of its list', ('names of the shot now', shot.stat().st_nlink, 'it is there', shot.is_file(), got[:60]))
            before = look.snapshot(c)
            at = self.left(home); far = self.root / 'far'; at.rename(far); self.link(at, far); self.judge('2h the working folder is a junction to another place', [c], bench.clear_home); tell('   what lies in the other place', sorted(p.name for p in far.rglob('*') if p.is_file())); os.rmdir(at)
            at = self.left(home); shutil.copytree(at, home / make.new_name()); got = tried(bench.clear_home); tell('2i a copy of a working folder beside it (another number)', (got[:200], len(list(home.glob('strehl-recipe-*')))))
            link = home / 'strehl-recipe-aaaaaaaaaaaa'; self.link(link, c); self.judge('2j a junction of that name to a capture', [c], bench.clear_home); os.rmdir(link)
            made = home / 'strehl-recipe-bbbbbbbbbbbb'; made.mkdir(); s = made.stat(); deep = Path(shutil.copytree(c, made / 'a/b')); (made / make.LIST).write_text(f'{s.st_dev:x}-{s.st_ino:x} 1\nd a\nd a/b\n' + ''.join(f'f a/b/{p.name}\n' for p in deep.glob('*.ARW')))
            self.judge('2k a FORGED list, true in number, that names the shots of a capture two down', [deep], bench.clear_home)
        for what, h in (('a capture', c), ('a folder in a capture', c / 'guide'), ('the parent of captures', c.parent), ('the parent of that', c.parent.parent)):
            with env(BENCH_HOME=h, TEMP=home, TMP=home): self.judge(f'2l clear_home with the home set to {what}', [c], bench.clear_home)
        j = self.root / 'jj'; self.link(j, c.parent)
        for what, h in (('a link to the parent of captures', j), ('the long form of a capture', '\\\\?\\' + str(c)), ('a capture with a dot and a slash', str(c) + '\\.\\'), ('a capture in capitals', str(c).upper())):
            with env(BENCH_HOME=h, TEMP=home, TMP=home): self.judge(f'2m clear_home with the home set to {what}', [c], bench.clear_home)
        os.rmdir(j); was = os.getcwd(); os.chdir(c)
        try:
            for h in ('.', 'guide', '..', c.drive):
                with env(BENCH_HOME=h, TEMP=home, TMP=home): self.judge(f'2n standing in a capture, the home is {h!r}', [c], bench.clear_home)
        finally: os.chdir(was)

    # ---- R3: new, never over ----
    def test_3_new(self):
        c = self.capture('f/one'); shot = sorted(c.glob('*.ARW'))[0]; fix = mock.Mock(hex='0123456789ab' + '0' * 20)
        for what in ('a file', 'an empty folder', 'a full folder', 'a junction to a capture', 'a second name of a shot'):
            s = self.twin('x' + str(abs(hash(what)))); at = s / 'recipe/.part-0123456789ab'; at.parent.mkdir()
            {'a file': lambda: at.write_text('mine'), 'an empty folder': at.mkdir, 'a full folder': lambda: (at.mkdir(), (at / 'x').write_text('mine')), 'a junction to a capture': lambda: self.link(at, c), 'a second name of a shot': lambda: os.link(shot, at)}[what]()
            os.utime(s, (OLD, OLD)); snap = look.snapshot(s)
            with mock.patch.object(lay.uuid, 'uuid4', lambda: fix): self.judge(f'3a the made-up name in the stack is {what} already', [s, c], lay.lay, s, self.laid_out(), 'mix', snap, self.base / 'kept')
            tell('   it is still there', os.path.lexists(at)); (os.rmdir if os.path.isjunction(at) else lambda p: None)(at)
        home = self.root / 'h'; home.mkdir(); s = self.twin('n')
        for what, plant in (('a full folder', lambda p: (p.mkdir(), (p / 'x').write_text('mine'))), ('a junction to a capture', lambda p: self.link(p, c))):
            p = home / 'strehl-recipe-0123456789ab'; plant(p)
            with env(BENCH_HOME=home), mock.patch.object(make.uuid, 'uuid4', lambda: fix): self.judge(f'3b the made-up name in the home is {what} already', [s, c], self.keep, s)
            tell('   it is still there', os.path.lexists(p)); (os.rmdir(p) if os.path.isjunction(p) else shutil.rmtree(p))
        for n in ('Recipe', 'RECIPE'):
            s = self.twin(f'cap{ord(n[1])}'); (s / n).mkdir(); (s / n / 'my notes.txt').write_text('mine'); os.utime(s, (OLD, OLD)); self.judge(f'3c my own folder {n} is there', [s], self.keep, s)
        s = self.twin('m'); tried(self.keep, s); (s / 'recipe/mix').rename(s / 'recipe/MIX'); os.utime(s, (OLD, OLD)); self.judge('3d a recipe of that name in capitals is there', [s], self.keep, s)
        # while Strehl runs: its output's name was looked at, and then waits as long as the merge lasts
        whole = shot.read_bytes(); real = render.watched; s = self.twin('r'); hit = []
        def ran(command, *a, **k):
            if any('merge:' in str(w) for w in command):
                stop = threading.Event()
                def plant():
                    while not stop.is_set():
                        for log in home.glob('strehl-recipe-*/strehl.log'):
                            with contextlib.suppress(OSError): os.link(shot, log.parent / 'master.tiff'); hit.append(1); return
                        time.sleep(.001)
                t = threading.Thread(target=plant); t.start()
                try: return real(command, *a, **k)
                finally: stop.set(); t.join()
            return real(command, *a, **k)
        with env(BENCH_HOME=home), mock.patch.object(W.render, 'watched', ran): got = tried(self.keep, s)
        tell('3e a second name of a foreign shot laid at Strehl\'s output while it runs', ('laid', len(hit), 'the shot is', 'as it was' if shot.read_bytes() == whole else 'WRITTEN OVER', got[:110]))

    # ---- R3: this disk, the other one, and between them ----
    def test_4_disks(self):
        other = Path(os.environ.get('R5_OTHER', r'C:\strehl-scratch\impl\tb-review-stackrecipe-ntfs')); other.mkdir(exist_ok=True)
        for what, at in (('ReFS', self.root), ('NTFS', other)):
            d = at / f'd-{uuid.uuid4().hex[:6]}'; d.mkdir(); (d / 'a').write_text('a'); (d / 'b').write_text('b'); (d / 'A1').mkdir(); (d / 'B1').mkdir(); (d / 'B2').mkdir(); (d / 'B2/x').write_text('x')
            def r(a, b):
                try: os.rename(d / a, d / b); return 'DONE'
                except OSError as e: return f'{type(e).__name__} {e.winerror}'
            try: open(d / 'B', 'xb'); x = 'DONE'
            except OSError as e: x = f'{type(e).__name__}'
            tell(f'4a {what}: xb on b under the name B; file on a file; folder on an empty, on a full folder; file on a folder', (x, r('a', 'B'), r('A1', 'B1'), r('A1', 'B2'), r('a', 'B1'), (d / 'b').read_text()))
            os.mkdir(d / 'T'); t = (d / 'T').stat().st_mtime_ns; time.sleep(.05); (d / 'T/x').mkdir(); u = (d / 'T').stat().st_mtime_ns; (d / 'T/x/y').write_text('1'); (d / 'T/x/z').mkdir(); os.rename(d / 'T/x/z', d / 'T/x/w'); os.unlink(d / 'T/x/y'); time.sleep(1.5); v = (d / 'T').stat().st_mtime_ns
            tell(f'4b {what}: a new folder moves the time of its parent; what happens two steps down does not', (u > t, v == u))
            shutil.rmtree(d)
        a, b = make.Own(self.root / 'one', judge=Path), make.Own(other / uuid.uuid4().hex[:8], judge=Path); a.write('x', b'1')
        tell('4c a rename from one drive to the other by Own.take', (tried(b.take, a, 'x', 'y'), 'the source is there', (a.top / 'x').is_file(), 'the target', (b.top / 'y').exists())); a.clear(); tell('   cleared', (b.clear(), b.top.exists()))
        s = self.twin('s'); home = other / 'home'; home.mkdir()
        with env(BENCH_HOME=home, TEMP=home, TMP=home): self.judge('4d home on the other drive: keep', [s], self.keep, s); self.judge('   and run', [s], bench.run_recipe, s, 'mix', self.root / 'out')
        tell('   left there', [p.name for p in home.iterdir()]); shutil.rmtree(home)
        far = other / 'st' / T.NAMED; shutil.copytree(self.bare, far); os.utime(far, (OLD, OLD)); t = far.stat().st_mtime_ns
        self.judge('4e the stack on NTFS, the home on ReFS: keep', [far], self.keep, far); tell('   the time of the stack', far.stat().st_mtime_ns == t); self.judge('   and run', [far], bench.run_recipe, far, 'mix', self.root / 'out2')
        shutil.rmtree(other / 'st')

    # ---- R4: the journal speaks of its own folder ----
    def test_5_journal(self):
        c = self.capture('f/one'); s = self.twin('a'); tried(self.keep, s); good = s / 'recipe/mix'; names = {p.name: make.sha(p) for p in good.iterdir() if p.name != lay.JOURNAL}
        def go(what, files, prep=lambda part: None, raw=None, others=()):
            part = s / 'recipe/.part-0123456789ab'
            if part.exists(): shutil.rmtree(part)
            shutil.copytree(good, part); (part / lay.JOURNAL).unlink(); (part / lay.JOURNAL).write_bytes(raw or lay._list(files)); prep(part); os.utime(s, (OLD, OLD)); before = {k: v for k, v in look.snapshot(s).items() if not k.startswith('recipe/.part')}; o = [(x, look.snapshot(x)) for x in others]
            got = tried(lay.take_back, s); now = {k: v for k, v in look.snapshot(s).items() if not k.startswith('recipe/.part')}
            tell('5 ' + what, f'{"as it was" if now == before else "CHANGED " + str(look.differs(before, now)[:3])}{"".join(" ; other " + str(look.differs(b, look.snapshot(x)) or "as it was") for x, b in o)} | in .part: {len(list(part.iterdir())) if part.exists() else "gone"} | {got[-150:]}')
        go('true', names); go('a name behind a colon', names | {'seal.json:x': '0' * 64}); go('a name with a dot at its end', names | {'seal.json.': names['seal.json']}); go('the short form of a name', names | {'RECIPE~1.TOM': names['recipe.toml']})
        go('its own name in capitals, a wrong hash', names | {'LAYING.JSON': '0' * 64}); go('names in capitals', {k.upper(): v for k, v in names.items()}); go('the text of recipe/ in its list, and other recipes there', names | {lay.MARK: hashlib.sha256(lay.SAYS).hexdigest()})
        go('names a shot by its ending', names | {'x.ARW': '0' * 64}); go('two keys of one name', None, raw=lay._list(names).replace(b'{"files"', b'{ "files"')); go('nested deep', None, raw=b'{"files":' * 100000)
        go('a file in it is a second name of a shot, not listed', names, lambda p: os.link(sorted(c.glob('*.ARW'))[0], p / 'z.bin'), others=[c]); shot = sorted(c.glob('*.ARW'))[0]
        go('a file in it is a second name of a shot, listed by its hash', names | {'z.bin': make.sha(shot)}, lambda p: os.link(shot, p / 'z.bin'), others=[c]); go('a folder in it', names | {'sub': '0' * 64}, lambda p: (p / 'sub').mkdir())
        part = s / 'recipe/.part-0123456789ab'; shutil.rmtree(part, ignore_errors=True); good.rename(part); os.utime(s, (OLD, OLD)); got = tried(lay.take_back, s); tell('5z the good recipe itself, renamed by hand to .part-…', ('gone' if not part.exists() else 'there', got[-120:]))
        s = self.twin('two'); before = look.snapshot(s); real, n = look.snapshot, []
        for when in (2, 3):                               # another call takes back while this one lays: no turn is held, as for a small stack
            s = self.twin(f'two{when}'); before = look.snapshot(s); n.clear()
            def snap(*a, **k):
                n.append(1)
                if len(n) == when: tell(f'   the other says ({when})', tried(lay.take_back, s)[-110:])
                return real(*a, **k)
            with mock.patch.object(look, 'snapshot', snap): got = tried(lay.lay, s, self.laid_out(), 'mix', before, self.base / 'kept')
            tell(f'5y a take_back in the middle of a laying, at its look number {when}', (look.differs(before, look.snapshot(s))[:3] or 'as it was', got[:150]))
        s = self.twin('par'); r = []; ts = [threading.Thread(target=lambda n=n: r.append((n, subprocess.run([sys.executable, '-B', '-c', f'print(1)']).returncode))) for n in range(2)]; [t.start() for t in ts]; [t.join() for t in ts]

    # ---- R5: every place ----
    def test_6_places(self):
        c = self.capture('f/one'); s = self.twin('a'); tried(self.keep, s); os.utime(s, (OLD, OLD)); home = self.root / 'h'; home.mkdir(); n = iter(range(99))
        code = f"import sys; sys.path.insert(0, {str(TREE)!r}); import bench; print(bench.%s)"
        def go(what, **more):
            for call, text in (('run', f"run_recipe({str(s)!r}, 'mix', {str(self.root / f'o{next(n)}')!r})"), ('keep', f"keep_recipe({str(s)!r})")):
                b = [(x, look.snapshot(x)) for x in (c, s)]; up = sorted(p.name for p in c.parent.iterdir())
                e = os.environ | {'BENCH_HOME': str(home)} | {k: str(v) for k, v in more.items()}; e = {k: v for k, v in e.items() if v != '-'}
                r = subprocess.run([sys.executable, '-B', '-c', code % text], env=e, capture_output=True, encoding='utf-8', errors='replace'); said = (r.stderr.strip() or r.stdout.strip()).splitlines()[-1:]
                tell(f'6 {what}: {call}', f'{" ; ".join("as it was" if not (d := look.differs(x, look.snapshot(p))) else f"CHANGED {d[:4]}" for p, x in b)} | beside: {sorted(set(p.name for p in c.parent.iterdir()) - set(up)) or "nothing"} | {r.returncode} {str(said)[:170]}')
        go('plain'); go('TMPDIR is a capture (Windows)', TMPDIR=c); go('TMPDIR is a capture, no TEMP, no TMP', TMPDIR=c, TEMP='-', TMP='-')
        go('BENCH_LOCKS is a capture', BENCH_LOCKS=c); go('BENCH_LOCKS is a folder in one', BENCH_LOCKS=c / 'guide'); go('BENCH_LOCKS is the folder of captures', BENCH_LOCKS=c.parent); go('BENCH_LOCKS is the stack\'s recipe/', BENCH_LOCKS=s / 'recipe')
        go('LOCALAPPDATA is a capture', LOCALAPPDATA=c); go('APPDATA and USERPROFILE are a capture', APPDATA=c, USERPROFILE=c); go('BENCH_HOME is two steps above captures', BENCH_HOME=self.root); go('BENCH_SHELF is a capture', BENCH_SHELF=c); go('BENCH_LANE climbs', BENCH_LANE='..\\..\\f\\one\\x')
        for what, out in (('in a capture', c / 'new'), ('three deep in one', c / 'x/y/z'), ('beside captures', c.parent / 'new'), ('recipe/ of the stack', s / 'recipe/new')):
            with env(BENCH_HOME=home): self.judge(f'6 --out {what}', [c, s], bench.run_recipe, s, 'mix', out)
        with env(BENCH_HOME=home, USERPROFILE=c): self.judge('6 --out three deep in a capture that is the person\'s HOME', [c, s], bench.run_recipe, s, 'mix', c / 'x/y/z'); tell('   made there', sorted(p.relative_to(c).as_posix() for p in c.rglob('*') if 'x' in p.relative_to(c).parts))

    # ---- the instant that is not covered ----
    def test_7_instant(self):
        real, wide = lay._time, []
        for i in range(12):
            s = self.twin(f't{i}'); mk = Path.mkdir; at = []
            def made(p, *a, **k):
                r = mk(p, *a, **k)
                if p.name == 'recipe': at.append(time.perf_counter_ns())
                return r
            def timed(*a):
                r = real(*a)
                if len(at) == 1: at.append(time.perf_counter_ns())
                return r
            snap = look.snapshot(s)
            with mock.patch.object(Path, 'mkdir', made), mock.patch.object(lay, '_time', timed): tried(lay.lay, s, self.laid_out(), 'mix', snap, self.base / 'kept')
            wide.append((at[1] - at[0]) / 1e3)
        tell('7a from recipe/ made to its time given back, microseconds, twelve times', sorted(round(w) for w in wide))
        s = self.twin('z'); (s / 'recipe').mkdir(); now = s.stat().st_mtime; tell('7b ended there: take_back says', tried(lay.take_back, s)[:170]); tell('   keep_recipe(stack) then', tried(bench.keep_recipe, s)[:120]); tell('   the time stays that of now', s.stat().st_mtime == now)
        got = tried(self.keep, s); tell('7c and a full keep after it: the time', (got[:50], 'that of the end by force' if s.stat().st_mtime == now else s.stat().st_mtime))

if __name__ == '__main__': unittest.main(argv=[sys.argv[0], *(f'P.{a}' for a in sys.argv[1:])] or None, defaultTest=None)
