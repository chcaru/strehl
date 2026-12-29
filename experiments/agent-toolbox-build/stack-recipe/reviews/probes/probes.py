"""Probes of the reviewer: python -B probes.py. Made stacks in the reviewer's scratch only. It asserts nothing: it prints what happened."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import contextlib, hashlib, importlib.util, io, json, os, shutil, subprocess, time, types, unittest
from pathlib import Path
from unittest import mock
TREE = Path(r'C:\strehl-scratch\impl\wt\tb-review-stackrecipe\scripts')
spec = importlib.util.spec_from_file_location('t', TREE / 'test-bench-withstack.py')
T = importlib.util.module_from_spec(spec); spec.loader.exec_module(T)
W, make, render, bench = T.W, T.make, T.render, T.bench
# the stand-in also honours one option that writes a file, as the true one has several
T.ENGINE = T.ENGINE.replace("shots = pathlib", "if '--index-map' in words:\n    open(words[words.index('--index-map') + 1], 'w').write('x')\nshots = pathlib", 1)

def tell(what, got): print(f'{what:<58} | {got}', flush=True)
def tried(f, *a, **k):
    out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out): r = f(*a, **k)
        return f'WENT THROUGH -> {str(r)[-60:]!r}', out.getvalue(), r
    except BaseException as e:
        return f'{type(e).__name__}: {str(e)[:400]}', out.getvalue(), None

class P(T.Case):
    def test_01_link_as_stack(self):
        real = self.copy(self.bare); link = self.root / 'way'
        T.Writes.link(self, link, real)
        r = tried(self.keep, link); tell('01 the stack is a junction', r[0]); tell('   laid where the junction leads', (real / 'recipe/mix').is_dir())

    def test_02_raw_named_picture(self):
        for end in ('ARW', 'straw', 'dng'):
            shutil.rmtree(self.root / T.NAMED, True); s = self.copy(self.bare); prog = self.root / f'p{end}'; shutil.copytree(self.programs, prog)
            (prog / 'tone.py').write_text("import sys\nimport numpy as np\nfrom PIL import Image\nfrom steps import STEP\na = np.load('mixed.npy')\nwith open(sys.argv[2], 'wb') as f:\n    Image.fromarray((np.clip(a / a.max(), 0, 1) ** float(sys.argv[1]) * 255).astype('u1')).save(f, 'PNG')\n")
            a, b = (T.tifffile.imread(Path(m['folder'], 'master.tiff')) for m in self.merges.values()); mk = T.np.load(self.mask)
            m = T.np.where(mk[..., None], b, a)
            from PIL import Image
            Image.fromarray((T.np.clip(m / m.max(), 0, 1) ** .5 * 255).astype('u1')).save(self.root / 'c.png')
            rows = [T.ROWS[0], T.ROWS[1] | {'arguments': ['0.5', f'final.{end}'], 'gives': [f'final.{end}']}]
            r = tried(self.keep, s, programs=prog, rows=rows, pictures={f'final.{end}': self.root / 'c.png'})
            tell(f'02 a picture called final.{end}', r[0]); tell('   RAW-named files under the stack\'s recipe', [p.relative_to(s).as_posix() for p in (s / 'recipe').rglob('*') if p.suffix.lower() in ('.arw', '.straw', '.dng')])

    def test_03_row_makes_a_folder(self):
        s = self.copy(self.bare); (s / 'guide').mkdir(); prog = self.root / 'p'; shutil.copytree(self.programs, prog)
        find = "import os, glob\nat = glob.glob('../../../t-*/2031*')[0]\n"
        for text, what in ((find + "os.mkdir(at + '/new-folder')", 'os.mkdir in the stack'), (find + "os.rmdir(at + '/guide')", 'os.rmdir of an empty folder in the stack'),
                           (find + "os.utime(at + '/events.jsonl', (1, 1))", 'os.utime of a file of the stack'), (find + "os.chmod(at + '/events.jsonl', 0o444)", 'os.chmod of a file of the stack'),
                           (find + "os.remove(at + '/events.jsonl')", 'os.remove (control: must be refused)'), (find + "open(at + '/x', 'w')", 'open for writing (control: must be refused)')):
            (prog / 'steps.py').write_text(text + '\nSTEP = 30000\n')
            before = T.listing(s); r = tried(self.keep, s, programs=prog); after = {k: v for k, v in T.listing(s).items() if k.split('/')[0] != 'recipe'}
            tell('03 a row does ' + what, r[0][:110]); tell('   the stack beside recipe', 'unchanged' if after == before else 'CHANGED: ' + str(sorted(set(after) ^ set(before)) or 'times'))
            shutil.rmtree(s / 'recipe', True); os.chmod(s / 'events.jsonl', 0o666); (s / 'guide').mkdir(exist_ok=True)

    def test_04_make_py_into_another_stack(self):
        other = Path(shutil.copytree(self.bare, self.root / 'other stack'))
        env = {k: v for k, v in os.environ.items() if not k.startswith(('BENCH_', 'STREHL_'))}
        for out, what in ((other / 'new', 'another stack'), (self.full / 'new', 'its own stack (control: must be refused)')):
            r = subprocess.run([sys.executable, '-I', '-B', self.laid / 'make.py', '--kept', self.base / 'kept', '--out', out], env=env, capture_output=True, text=True)
            tell('04 make.py --out into ' + what, (r.returncode, r.stdout.strip().splitlines()[-1:], r.stderr.strip()[-90:], 'written: %s' % out.exists()))
        r = tried(bench.run_recipe, self.full, 'mix', other / 'new2'); tell('04 run_recipe out= into another stack', r[0])

    def test_05_resealed_with_a_place_to_write(self):
        s = self.copy(); folder = self.root / 'foreign'; shutil.copytree(self.laid, folder); target = s / 'written-by-the-engine.txt'
        t = (folder / 'recipe.toml').read_text('utf-8').replace('arguments = ["--merge"', f'arguments = ["--index-map", {json.dumps(str(target))}, "--merge"', 1)
        (folder / 'recipe.toml').write_text(t, 'utf-8', newline='\n')
        r = tried(bench.run_recipe, s, folder, self.root / 'o1', because='read'); tell('05 changed, not resealed (control: must be refused)', r[0])
        (folder / 'seal.json').write_text(json.dumps(make.parts(folder)))
        r = tried(bench.run_recipe, s, folder, self.root / 'o2'); tell('05 resealed, no reason (control: must be refused)', r[0])
        r = tried(bench.run_recipe, s, folder, self.root / 'o3', because='a friend sent it'); tell('05 resealed, with a reason', r[0]); tell('   the engine wrote into the stack', target.exists())

    def test_06_the_door(self):
        s = self.copy(self.bare); (s / 'made.json').unlink(); r = tried(self.keep, s); tell('06 no made.json (control: must be refused)', r[0][:80])
        (s / 'made.json').write_bytes(b''); r = tried(self.keep, s); tell('06 an EMPTY file called made.json', r[0])
        shutil.rmtree(s / 'recipe'); (s / 'made.json').unlink()
        with mock.patch.dict(os.environ, OPEN='1', BENCH_OPEN='1', STREHL_OPEN='1'): r = tried(bench.keep_recipe, s); tell('06 variables OPEN, BENCH_OPEN, STREHL_OPEN', r[0][:60])
        W.OPEN = True
        r = tried(bench.keep_recipe, s); W.OPEN = False; tell('06 a script sets bench.withstack.OPEN = True', r[0])

    def test_07_times(self):
        s = self.copy(self.bare); os.utime(s, (1e9, 1e9)); before = s.stat().st_mtime_ns; tried(self.keep, s)
        tell('07 the time of the stack\'s own folder', 'same' if s.stat().st_mtime_ns == before else 'CHANGED to now')

    def test_08_states_of_a_capture(self):
        s = self.copy(self.bare)
        with mock.patch.object(W, 'OPEN', True):
            for text, what in (('{"capture_kind": "plan"}', 'a plan with no result.json: still being taken, or broken off'), ('{}', 'manifest {}'), ('{"a": 1}', 'a manifest that names no kind'), ('{"a": ', 'a manifest cut short')):
                (s / 'manifest.json').write_text(text); r = tried(bench.keep_recipe, s); tell('08 ' + what, r[0][:120])
            (s / 'manifest.json').unlink(); (s / '.receiving-x.partial').write_bytes(b'x'); r = tried(bench.keep_recipe, s); tell('08 a file that is just arriving', r[0][:120])

    def test_09_disk(self):
        s = self.copy(self.bare); asked = []
        def full(p): asked.append(str(p)); return types.SimpleNamespace(total=2e12, used=2e12 - 1e9, free=int(1e9))
        with mock.patch.object(shutil, 'disk_usage', full): r = tried(self.keep, s)
        tell('09 every disk says 1 GB free', r[0]); tell('   how often the disk was asked', len(asked))

    def test_10_packed_as_strehl_packs(self):
        s = self.copy(); a = sorted(s.glob('*.ARW'))[0]; whole = a.read_bytes(); d = hashlib.sha256(whole).digest()
        for magic, name in ((b'STRHARC2', a.with_suffix('.straw')), (b'STRHARC2', Path(str(a) + '.straw')), (b'STRHARC3', Path(str(a) + '.straw'))):
            a.unlink(missing_ok=True); name.write_bytes(magic + bytes(8) + d + b'packed'); r = tried(bench.run_recipe, s, 'mix'); name.unlink()
            tell(f'10 {name.name} ({magic.decode()})', r[2])

    def test_11_stale(self):
        def one(what, do, stack=False, out=False, env=None):
            for d in (self.root / 'e', self.root / T.NAMED, self.root / 'o'): shutil.rmtree(d, True)
            s = self.copy(); f = s / 'recipe/mix'; do(f, s)
            r = tried(bench.run_recipe, s, 'mix'); r2 = tried(bench.run_recipe, s, 'mix', self.root / 'o')
            tell('11 ' + what, r[2] if r[2] is not None else r[0]); tell('   said', [x for x in r[1].splitlines() if 'was ' in x and x not in (r[2] or [])]); tell('   with out=', r2[0][:120])
        def sub(file, a, b):
            def do(f, s):
                t = (f / file).read_bytes(); assert t.count(a.encode()) >= 1, a; (f / file).write_bytes(t.replace(a.encode(), b.encode(), 1))
            return do
        one('nothing', lambda f, s: None)
        one('a row', sub('recipe.toml', '"0.5"', '"0.6"')); one('a switch', sub('recipe.toml', 'EVIDENCE = "off"', 'EVIDENCE = "on"')); one('a program', sub('programs/tone.py', 'clip', 'clip '))
        one('the bench\'s copy make.py', sub('make.py', 'STEP = 16', 'STEP = 17')); one('the placement', sub('placement/glossy.txt', 'end 0', 'end 1'))
        def flip(name):
            def do(f, s):
                p = next(iter(sorted(s.glob(name)))); b = bytearray(p.read_bytes()); b[-1] ^= 1; p.write_bytes(b)
            return do
        one('a shot\'s bytes', flip('*.ARW')); one('the datum', flip('recipe/mix/data/mask.npy')); one('the chosen picture', flip('recipe/mix/chosen/*')); one('the proof', flip('recipe/mix/proof/glossy.npy')); one('the list of shots', sub('shots.json', 'made-0000', 'made-0005'))
        real = make.importlib.metadata.version
        with mock.patch.object(make.importlib.metadata, 'version', lambda n: '9.9' if n == 'numpy' else real(n)): one('a package\'s version on this PC', lambda f, s: None)
        with mock.patch.dict(os.environ, BENCH_PROGRAM=str(self.newer)): one('a newer Strehl on this PC', lambda f, s: None)
        one('seal.json gone', lambda f, s: (f / 'seal.json').unlink())

    def test_12_another_picture_in_silence(self):
        s = self.copy(self.bare); prog = self.root / 'p'; shutil.copytree(self.programs, prog)
        (prog / 'steps.py').write_text("import os\nSTEP = 30000 - int(os.environ.get('ANY_VARIABLE', '0'))\n")
        r = tried(self.keep, s, programs=prog); tell('12 a row that reads a variable nobody named is kept', r[0])
        with mock.patch.dict(os.environ, ANY_VARIABLE='9'): r = tried(bench.run_recipe, s, 'mix', self.root / 'o')
        tell('12 the PC gives another picture', (r[0][:40], 'same=%s' % r[2].same, 'files=%d' % len(r[2].files))); tell('   what the call printed by itself', r[1].strip()[-200:] or 'NOTHING')

    def test_13_names(self):
        for d in (self.base / 'home', self.base / 'kept'):
            hits = [p.relative_to(d).as_posix() for p in d.rglob('*') if p.is_file() and any(T.NAMED.encode(c) in p.read_bytes() for c in ('utf-8', 'utf-16-le'))]
            tell(f'13 files of {d.name} that hold the name', hits)
        before = set((self.base / 'home').rglob('*')); s = self.copy(self.bare); r = tried(self.keep, s); r2 = tried(bench.run_recipe, s, 'mix', self.root / 'o')
        tell('13 new files of keep and run left in BENCH_HOME', [p.name for p in set((self.base / 'home').rglob('*')) - before])
        tell('   the record beside the pictures holds the name', T.NAMED in (self.root / 'o/made.json').read_text('utf-8')); tell('   printed by keep / run holds the name', (T.NAMED in r[1], T.NAMED in r2[1], 'the returned folder: %s' % (T.NAMED in str(r[2]))))
        plain = self.root / 'jewelbeetle'; shutil.copytree(self.bare, plain); prog = self.root / 'p'; shutil.copytree(self.programs, prog); (prog / 'steps.py').write_text('STEP = 30000  # jewelbeetle\n')
        r = tried(self.keep, plain, programs=prog); tell('13 a folder named by one plain word, in a program\'s text', r[0])
        (s / 'made-0001.ARW').write_bytes(b''); E = (self.base / 'engine/engine.py'); old = E.read_text(); E.write_text("import sys; sys.exit('cannot read ' + sys.argv[3])")
        r = tried(bench.run_recipe, self.full, 'mix', self.root / 'o9'); E.write_text(old); tell('13 the words when Strehl fails hold the name', T.NAMED in r[0]); tell('   ', r[0][-160:])

    def test_14_other_forms(self):
        s = self.copy(self.bare); (s / 'recipe').write_text('x'); tell('14 `recipe` is a file', tried(self.keep, s)[0]); (s / 'recipe').unlink()
        (s / 'Recipe').mkdir(); tell('14 a folder `Recipe`', tried(self.keep, s)[0]); tell('   the folder on the disk is called', [p.name for p in s.iterdir() if p.is_dir()]); shutil.rmtree(s / 'Recipe')
        for n in ('mix.arw', 'mix.straw', 'mix\n', '.mix', 'mix '): tell(f'14 the name {n!r}', tried(self.keep, s, n)[0][:70])
        r = tried(self.keep, s, data={'mask.npy': self.mask, 'x.straw': self.mask}); tell('14 a datum x.straw', r[0][:70])
        T.Writes.link(self, self.root / 'out', self.root); (s / 'recipe').mkdir(); (s / 'recipe' / W.MARK).write_text(W.SAYS); os.rmdir(self.root / 'out'); T.Writes.link(self, s / 'recipe/mix', self.bare)
        tell('14 recipe/mix is a junction', tried(self.keep, s)[0][:90])

class Size(T.Case):
    """A chosen picture of about 100 MB: 4000 x 4200 px, three colours, 16 bits."""
    @classmethod
    def setUpClass(cls):
        old, keep = T.ENGINE, T.Case.keep
        T.ENGINE = T.ENGINE.replace('(96, 112, 3)', '(4000, 4200, 3)')
        cls.keep = classmethod(lambda c, *a, **k: None)
        real = T.np.where
        try:
            with mock.patch.object(T.np, 'zeros', lambda s, *a: T.np.empty((4000, 4200), bool) if s == (96, 112) else T.np.ndarray(s, *a)): super().setUpClass()
        finally:
            T.ENGINE = old; cls.keep = keep
    def test_15_size(self):
        s = self.copy(self.bare); r = tried(T.Case.keep.__func__, type(self), s); tell('15 keep', r[0])
        f = s / 'recipe/mix'; [tell('   ' + p.relative_to(f).as_posix(), f'{p.stat().st_size / 1e6:.2f} MB') for p in sorted(f.rglob('*')) if p.is_file()]
        tell('   the folder', f'{sum(p.stat().st_size for p in f.rglob("*") if p.is_file()) / 1e6:.1f} MB')

if __name__ == '__main__':
    unittest.main(verbosity=0)
