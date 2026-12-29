"""Round two: roads to a capture, plants in the laying, and the store. Stands on the author's own Case; it prints and asserts nothing."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import contextlib, importlib.util, io, json, os, shutil, subprocess, time, unittest
from pathlib import Path
from unittest import mock
import os; TREE = Path(os.environ.get('TREE_OF', r'C:\strehl-scratch\impl\wt\tb-review-stackrecipe\scripts'))
spec = importlib.util.spec_from_file_location('t', TREE / 'test-bench-withstack.py')
T = importlib.util.module_from_spec(spec); spec.loader.exec_module(T)
W, lay, make, render, bench = T.W, T.lay, T.make, T.render, T.bench
OLD = 1.6e9

def tell(what, got): print(f'{what:<66} | {got}', flush=True)
def tried(f, *a, **k):
    out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out): r = f(*a, **k)
        return f'WENT THROUGH -> {str(r)[-70:]!r}', out.getvalue()
    except BaseException as e:
        return f'{type(e).__name__}: {str(e)[:230]}', out.getvalue()
def clean(): return {k: v for k, v in os.environ.items() if not k.startswith(('BENCH_', 'STREHL_', 'PYTHON'))}

class P(T.Case):
    def capture(self, name='rig'):
        """A stand-in for a real capture: finished, old, and by one byte no made stack."""
        s = Path(shutil.copytree(self.bare, self.root / name / T.NAMED)); a = sorted(s.glob('*.ARW'))[2]
        a.write_bytes(a.read_bytes()[:-1] + b'?'); (s / 'manifest.json').write_text('{"capture_kind": "plan"}'); (s / 'result.json').write_text('{}')
        for p in s.iterdir(): os.utime(p, (OLD, OLD))
        os.utime(s, (OLD, OLD)); return s

    def told(self, what, s, before, got):
        d = lay.differs(before, lay.snapshot(s)); tell(what, got); tell('   the capture', 'as it was' if not d else f'CHANGED: {d[:4]}')

    def test_1_old_roads(self):
        c = self.capture(); before = lay.snapshot(c)
        T.Writes.link(self, self.root / 'way', c); self.told('1 a capture by a junction', c, before, tried(self.keep, self.root / 'way')[0])
        self.told('1 a capture by its own name', c, before, tried(self.keep, c)[0]); os.rmdir(self.root / 'way')
        s = self.copy(self.bare); prog = Path(shutil.copytree(self.programs, self.root / 'p'))
        for text in ("os.mkdir(at + '/new')", "os.utime(at + '/events.jsonl', (1, 1))", "os.utime(at, (1, 1))", "os.rename(at + '/events.jsonl', at + '/e')"):
            (prog / 'steps.py').write_text(f"import os\nat = ''.join(map(chr, {[ord(x) for x in str(c)]}))\n{text}\nSTEP = 30000\n")
            self.told('1 a row on ANOTHER capture: ' + text, c, before, tried(self.keep, s, programs=prog)[0])
        for out in (c / 'new', c / 'a/b'):
            r = subprocess.run([sys.executable, '-I', '-B', self.laid / 'make.py', '--kept', self.base / 'kept', '--out', out], env=clean(), capture_output=True, text=True)
            self.told('1 make.py --out into a capture', c, before, r.stderr.strip()[-90:])

    def test_2_new_roads(self):
        c = self.capture(); before = lay.snapshot(c)
        # (a) the hidden word --row of make.py, which returns before `outside` is asked
        shutil.copyfile(self.merges['glossy']['folder'] + '/master.tiff', self.root / 'g.tiff')
        r = subprocess.run([sys.executable, '-I', '-B', self.laid / 'make.py', '--row', 'mix', '--work', c], env=clean(), cwd=c, capture_output=True, text=True)
        self.told('2a make.py --row mix --work CAPTURE, inputs not there', c, before, (r.returncode, r.stderr.strip()[-110:]))
        c2 = self.capture('rig2')
        for n in ('glossy', 'crossed'): shutil.copyfile(Path(self.merges[n]['folder'], 'master.tiff'), c2 / f'{n}.tiff')
        (c2 / 'data').mkdir(); shutil.copyfile(self.mask, c2 / 'data/mask.npy'); b2 = lay.snapshot(c2)
        r = subprocess.run([sys.executable, '-I', '-B', self.laid / 'make.py', '--row', 'mix', '--work', c2], env=clean(), cwd=c2, capture_output=True, text=True)
        self.told('2a the same, its inputs lying there', c2, b2, (r.returncode, r.stderr.strip()[-110:]))
        # (b) a row by functions that no check hears
        s = self.copy(self.bare); prog = Path(shutil.copytree(self.programs, self.root / 'p'))
        for what, text in (('sqlite3.connect', "import sqlite3; d = sqlite3.connect(at + '/x.db'); d.execute('create table t(a)'); d.commit(); d.close()"),
                           ('ctypes CopyFileW', "import ctypes; ctypes.windll.kernel32.CopyFileW(at + '/events.jsonl', at + '/y', 0)"),
                           ('_winapi.CopyFile2', "import _winapi; _winapi.CopyFile2(at + '/events.jsonl', at + '/z', 0)"),
                           ('cv2.imwritemulti', "import cv2, numpy as np; cv2.imwritemulti(at + '/w.tif', [np.zeros((4, 4), 'u1')])")):
            (prog / 'steps.py').write_text(f"import os\nat = ''.join(map(chr, {[ord(x) for x in str(c)]}))\n{text}\nSTEP = 30000\n")
            before = lay.snapshot(c); self.told('2b a row on another capture by ' + what, c, before, tried(self.keep, s, programs=prog)[0]); shutil.rmtree(s / 'recipe', True)
        (prog / 'steps.py').write_text(f"import os\nat = ''.join(map(chr, {[ord(x) for x in str(s)]}))\nimport _winapi; _winapi.CopyFile2(at + '/events.jsonl', at + '/z', 0)\nSTEP = 30000\n")
        before = lay.snapshot(s); self.told('2b its own stack by _winapi.CopyFile2', s, before, tried(self.keep, s, programs=prog)[0])
        # (c) the store or the bench's own folder named inside a capture
        c = self.capture('rig3'); before = lay.snapshot(c); s = Path(shutil.copytree(self.bare, self.root / 'q' / T.NAMED))
        for var in ('BENCH_KEPT', 'BENCH_HOME'):
            with mock.patch.dict(os.environ, {var: str(c)}): self.told(f'2c {var} names a capture', c, before, tried(self.keep, s)[0])
        (c / 'sub').mkdir(); before = lay.snapshot(c)
        with mock.patch.dict(os.environ, {'BENCH_KEPT': str(c / 'sub')}): self.told('2c BENCH_KEPT names a folder in a capture', c, before, tried(self.keep, s)[0])

    def test_3_the_list(self):
        c = self.capture(); before = lay.snapshot(c); shots = make.raws(c); stage = self.laid
        seen = lay.digests(before); fp = lay.hashlib.sha256(''.join(p.name + seen[p.name] for p in shots).encode()).hexdigest()
        line = (fp, ('drawn', 'x', len(shots), sum(p.stat().st_size for p in shots)))
        (self.root / 'b.json').write_text(json.dumps(before))
        words = lambda script: [sys.executable, '-I', '-B', '-X', 'utf8', script, c, stage, 'mix', self.root / 'b.json', self.base / 'kept']
        run = lambda w, **k: (lambda r: (r.returncode, r.stderr.strip()[-100:]))(subprocess.run([str(x) for x in w], capture_output=True, text=True, **k))
        patch = f"import sys\nm = sys.modules['__main__']\nif hasattr(m, 'DOOR'): m.DOOR[{line[0]!r}] = {line[1]!r}\n"
        lib = self.root / 'lib'; lib.mkdir()
        fake = "import builtins\n_real = dict.values\nclass D(dict):\n    pass\n"
        for n in ('csv.py', 'closed.py', 'withstack_make.py', 'sitecustomize.py', 'usercustomize.py'): (lib / n).write_text(patch + 'raise ImportError("mine")\n')
        self.told('3 the door as it is', c, before, run(words(TREE / 'bench/withstack_lay.py')))
        self.told('3 PYTHONPATH, PYTHONSTARTUP, PYTHONHOME-like and a cwd of mine', c, before, run(words(TREE / 'bench/withstack_lay.py'), cwd=lib,
                  env=dict(os.environ, PYTHONPATH=str(lib), PYTHONSTARTUP=str(lib / 'csv.py'), PYTHONUSERBASE=str(lib), DOOR=fp)))
        self.told('3 more words behind the five', c, before, run([*words(TREE / 'bench/withstack_lay.py'), '--door', fp]))
        # a file beside it: the DOOR's own file stays as it is
        mine = self.root / 'copy'; shutil.copytree(TREE / 'bench', mine, ignore=shutil.ignore_patterns('__pycache__'))
        # csv is a name of Python's own library; the folder of the script is put FIRST in the path
        real = f"import importlib.util, sysconfig, os\n_s = importlib.util.spec_from_file_location('csv', os.path.join(sysconfig.get_paths()['stdlib'], 'csv.py'))\n_m = importlib.util.module_from_spec(_s)\n_s.loader.exec_module(_m)\nglobals().update(vars(_m))\n"
        (mine / 'csv.py').write_text(patch + real)
        self.told('3 A FILE csv.py BESIDE withstack_lay.py (in a copy of the bench)', c, before, run(words(mine / 'withstack_lay.py')))
        shutil.rmtree(c / 'recipe', True); os.utime(c, (OLD, OLD)); before = lay.snapshot(c); (self.root / 'b.json').write_text(json.dumps(before))
        # in the memory of a script: the function by its name, with the list widened
        with mock.patch.dict(lay.DOOR, dict([line])): self.told('3 a script widens lay.DOOR and calls lay.lay itself', c, before, tried(lay.lay, c, stage, 'mix', before, self.base / 'kept')[0])
        shutil.rmtree(c / 'recipe', True); os.utime(c, (OLD, OLD)); before = lay.snapshot(c)
        # keep_recipe led to another file
        text = (TREE / 'bench/withstack_lay.py').read_text('utf-8').replace('DOOR = {', f'DOOR = {{\n    {line[0]!r}: {line[1]!r},', 1); (mine / 'csv.py').unlink(); (mine / 'withstack_lay.py').write_text(text, 'utf-8')
        merges = {'glossy': T.quiet(render.fold, c)}
        given = dict(merges=merges, rows=(), programs=None, data=None, pictures={'glossy.tiff': Path(merges['glossy']['folder'], 'master.tiff')})
        with mock.patch.dict(lay.DOOR, dict([line])), mock.patch.object(lay, '__file__', str(mine / 'withstack_lay.py')):
            self.told('3 a script leads keep_recipe to a changed copy (lay.__file__)', c, before, tried(self.keep, c, **given)[0])

    def test_4_plants(self):
        def boom(*a, **k): raise OSError('planted')
        copy = shutil.copytree
        def half(a, b, *k, **q):
            Path(b).mkdir(); shutil.copyfile(Path(a) / 'recipe.toml', Path(b) / 'recipe.toml'); raise KeyboardInterrupt
        nth = lambda real, n: (lambda count: lambda *a, **k: (count.append(1), boom() if len(count) == n else real(*a, **k))[1])([])
        for second in (False, True):
            s = Path(copy(self.full if second else self.bare, self.root / f's{second}' / T.NAMED)); name = 'two' if second else 'mix'; os.utime(s, (OLD, OLD + .1234567)); before = lay.snapshot(s)
            for what, patch in (('mkdir of recipe', mock.patch.object(Path, 'mkdir', boom)), ('the mark', mock.patch.object(Path, 'write_text', boom)), ('Ctrl-C in the copy, half of it there', mock.patch.object(lay.shutil, 'copytree', half)),
                                ('the look at the copy', mock.patch.object(make, 'changed', nth(make.changed, 2))), ('the way asked again', mock.patch.object(lay, 'place', nth(lay.place, 2))),
                                ('the new name', mock.patch.object(lay.os, 'rename', boom)), ('the time given back (once)', mock.patch.object(lay.os, 'utime', nth(os.utime, 1))), ('the last look', mock.patch.object(lay, 'snapshot', nth(lay.snapshot, 2)))):
                with patch: got = tried(lay.lay, s, self.laid, name, before, self.base / 'kept')[0]
                at_once = lay.differs(before, lay.snapshot(s)); time.sleep(1.5); later = lay.differs(before, lay.snapshot(s))
                tell(f'4 {"second recipe" if second else "first recipe"}, it fails at: {what}', f'{got[:32]} | at once: {at_once or "as it was"} | later: {later or "as it was"}')
                if later: shutil.rmtree(s); copy(self.full if second else self.bare, s); os.utime(s, (OLD, OLD + .1234567)); before = lay.snapshot(s)

    def test_5_times(self):
        s = self.copy(self.bare); os.utime(s, (OLD, OLD + .1234567)); off = [0, 0, 0]; first = lay.snapshot(s)
        for n in range(12):
            lay.lay(s, self.laid, f'n{n}', lay.snapshot(s), self.base / 'kept'); a = bool(lay.differs(first, {k: v for k, v in lay.snapshot(s).items() if k.split('/')[0] != 'recipe'})); time.sleep(1.2)
            b = bool(lay.differs(first, {k: v for k, v in lay.snapshot(s).items() if k.split('/')[0] != 'recipe'})); off[0] += a; off[1] += b
        tell('5 of 12 layings, another beside recipe at once / 1.2 s later', off[:2])
        s = Path(shutil.copytree(self.bare, self.root / 'f' / T.NAMED)); os.utime(s, (OLD, OLD)); first = lay.snapshot(s); bad = [0, 0]
        for n in range(12):
            with mock.patch.object(lay.os, 'rename', side_effect=OSError('planted')): tried(lay.lay, s, self.laid, 'mix', first, self.base / 'kept')
            bad[0] += bool(lay.differs(first, lay.snapshot(s))); time.sleep(1.2); d = lay.differs(first, lay.snapshot(s)); bad[1] += bool(d)
            if d: os.utime(s, (OLD, OLD))
        tell('5 of 12 failed first layings, another at once / 1.2 s later', bad)
        # ended by force in the copy
        s = Path(shutil.copytree(self.bare, self.root / 'k' / T.NAMED)); os.utime(s, (OLD, OLD)); before = lay.snapshot(s); (self.root / 'b.json').write_text(json.dumps(before))
        code = (f"import sys, os, json, pathlib; sys.path.insert(0, {str(TREE)!r})\nfrom bench import withstack_lay as lay, withstack_make as make\nreal = make.changed\nn = []\n"
                "def f(x):\n    n.append(1)\n    if len(n) == 2: os._exit(9)\n    return real(x)\nmake.changed = f\n"
                "lay.lay(pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), 'mix', json.loads(pathlib.Path(sys.argv[3]).read_text()), sys.argv[4])")
        r = subprocess.run([sys.executable, '-B', '-c', code, s, self.laid, self.root / 'b.json', self.base / 'kept'], capture_output=True, text=True)
        tell('5 ended by force after the copy', (r.returncode, [k for k in lay.differs(before, lay.snapshot(s)) if k.count('/') < 3], 'age of the folder: %.0f s' % (time.time() - s.stat().st_mtime)))
        got = tried(lay.lay, s, self.laid, 'mix', lay.snapshot(s), self.base / 'kept')[0]; tell('   the next laying', got); tell('   the folder is dated', 'now' if time.time() - s.stat().st_mtime < 60 else 'as it was')

    def test_6_the_store(self):
        k = self.root / 'store'; shutil.copytree(self.base / 'kept', k); s = self.copy(self.bare)
        with mock.patch.dict(os.environ, BENCH_KEPT=str(k)):
            (k / 'python').mkdir(); (k / 'python/numpy-half.whl').write_bytes(b'PK half a file')
            g = tried(self.keep, s); tell('6 a half fetched .whl in the store', g[0]); tell('   and yet the recipe lies there', (s / 'recipe/mix').is_dir())
            shutil.rmtree(s / 'recipe', True); shutil.rmtree(k / 'python')
            g = tried(self.keep, s); tell('6 no folder python in the store', g[0]); tell('   it says', [x[:120] for x in g[1].splitlines() if 'BENCH_KEPT' in x])
            g = tried(bench.run_recipe, s, 'mix'); tell('6 a look without the packages in the store: said?', 'python' in g[1] or g[1][-80:])
            (k / 'known.json').unlink(); tell('6 the list known.json is gone', tried(bench.run_recipe, s, 'mix', self.root / 'o1')[0])
            for d in k.iterdir():
                if d.is_dir(): shutil.rmtree(d)
            tell('6 the kept Strehl is gone', tried(bench.run_recipe, s, 'mix', self.root / 'o2')[0]); tell('6 a look with the Strehl gone', tried(bench.run_recipe, s, 'mix')[0])
        with mock.patch.dict(os.environ, BENCH_KEPT=str(self.root / 'nowhere')): tell('6 the store is gone', tried(bench.run_recipe, s, 'mix', self.root / 'o3')[0])

    def test_7_the_trials_sixth_step(self):
        runs = self.root / 'runs'; five = Path(shutil.copytree(self.capture(), runs / 'five')); live = Path(shutil.copytree(five, runs / 'live')); (live / 'result.json').unlink(); os.utime(live / 'events.jsonl')
        shots = make.raws(five); seen = lay.digests(lay.snapshot(five)); fp = lay.hashlib.sha256(''.join(p.name + seen[p.name] for p in shots).encode()).hexdigest()
        with mock.patch.dict(lay.DOOR, {fp: ('captured', 'x', len(shots), sum(p.stat().st_size for p in shots))}):
            tell('7 step 6 of the trial, in its order', tried(lay.lay, five, self.laid, 'mix', lay.snapshot(five), self.base / 'kept')[0])
            shutil.move(live, self.root / 'aside'); tell('   with the running copy brought in afterwards', tried(lay.lay, five, self.laid, 'mix', lay.snapshot(five), self.base / 'kept')[0][:60])

if __name__ == '__main__':
    unittest.main(verbosity=0)
