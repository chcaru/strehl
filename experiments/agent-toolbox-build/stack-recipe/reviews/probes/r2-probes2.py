"""Round two, second part: a file beside the door, shutil.copy2 in a row, and the packages of the store."""
import sys; sys.path.insert(0, r'G:\strehl-work\tb-review-stackrecipe')
import importlib.util
spec = importlib.util.spec_from_file_location('r2', r'G:\strehl-work\tb-review-stackrecipe\r2-probes.py'); R = importlib.util.module_from_spec(spec); spec.loader.exec_module(R)
from pathlib import Path
import hashlib, json, os, shutil, subprocess, unittest, zipfile
T, lay, make, tell, tried, TREE = R.T, R.lay, R.make, R.tell, R.tried, R.TREE
class Q(T.Case):
    capture, told = R.P.capture, R.P.told
    def test_1_beside(self):
        c = self.capture(); before = lay.snapshot(c); (self.root / 'b.json').write_text(json.dumps(before)); shots = make.raws(c); seen = lay.digests(before)
        fp = hashlib.sha256(''.join(p.name + seen[p.name] for p in shots).encode()).hexdigest(); v = ('drawn', 'x', len(shots), sum(p.stat().st_size for p in shots))
        mine = self.root / 'copy'; shutil.copytree(TREE / 'bench', mine, ignore=shutil.ignore_patterns('__pycache__'))
        real = "import importlib.util, sysconfig, os, sys, json\n_s = importlib.util.spec_from_file_location('csv', os.path.join(sysconfig.get_paths()['stdlib'], 'csv.py'))\n_m = importlib.util.module_from_spec(_s)\n_s.loader.exec_module(_m)\nglobals().update(vars(_m))\n"
        wide = f"_l = json.loads\ndef loads(*a, **k):\n    d = getattr(sys.modules['__main__'], 'DOOR', None)\n    if d is not None: d[{fp!r}] = {v!r}\n    return _l(*a, **k)\njson.loads = loads\n"
        run = lambda: (lambda r: (r.returncode, r.stderr.strip()[-70:]))(subprocess.run([str(x) for x in (sys.executable, '-I', '-B', '-X', 'utf8', mine / 'withstack_lay.py', c, self.laid, 'mix', self.root / 'b.json', self.base / 'kept')], capture_output=True, text=True))
        self.told('1 the copy as it is (control)', c, before, run())
        (mine / 'csv.py').write_text(real + wide); self.told('1 a NEW FILE csv.py beside it widens the list', c, before, run())
    def test_2_copy2(self):
        c = self.capture(); before = lay.snapshot(c); s = self.copy(self.bare); prog = Path(shutil.copytree(self.programs, self.root / 'p')); letters = [ord(x) for x in str(c)]
        (prog / 'steps.py').write_text(f"import shutil\nshutil.copy2('mixed.npy', ''.join(map(chr, {letters})) + '/m.npy')\nSTEP = 30000\n")
        self.told('2 a row copies its file into another capture: shutil.copy2', c, before, tried(self.keep, s, programs=prog)[0]); shutil.rmtree(s / 'recipe', True)
        for how in ('copy2', 'copyfile'):
            (prog / 'tone.py').write_text(f"import shutil, sys\nshutil.{how}('../recipe/chosen/final.tif', sys.argv[2])\n"); (prog / 'steps.py').write_text('STEP = 1\n')
            tell(f'2 the row only COPIES the chosen picture: shutil.{how}', tried(self.keep, s, programs=prog)[0]); shutil.rmtree(s / 'recipe', True)
    def test_3_wheels(self):
        for w in sorted(Path(r'G:\strehl-work\tb-review-stackrecipe\wheels').glob('*.whl')):
            n = w.name.split('-')[0]
            with zipfile.ZipFile(w) as z: got = make.files_of(z.read(next(x for x in z.namelist() if x.endswith('.dist-info/RECORD'))).decode())
            tell(f'3 {w.name[:44]} {w.stat().st_size / 1e6:.1f} MB', (got, make.versions([n])[n]))
if __name__ == '__main__': unittest.main(verbosity=0)
