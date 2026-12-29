import sys; sys.path.insert(0, r'G:\strehl-work\tb-review-stackrecipe')
from probes import *
class Q(T.Case):
    def test_16_named_as_the_rig_names(self):
        up = self.root / 'StrehlCaptures'; up.mkdir(); s = Path(shutil.copytree(self.bare, up / 'stack-1700000000000-42')); (s / 'transfer-receipts.jsonl').write_text('{}')
        r = tried(self.keep, s); tell('16 door shut: a stack in a folder StrehlCaptures, with made.json', r[0])
    def test_17_ended_by_force(self):
        s = self.copy(self.bare); code = f'''
import sys, os; sys.argv=['x']; sys.path.insert(0, r'G:\\strehl-work\\tb-review-stackrecipe')
from bench import withstack as W
import shutil, pathlib
real = shutil.copytree
def half(a, b, *p, **k):
    real(a, b, *p, **k); os._exit(9)
shutil.copytree = half
W._kept = lambda: pathlib.Path(r'{self.base / "kept"}')
W._lay(r'{s}', pathlib.Path(r'{self.laid}'), 'mix')
'''
        f = self.root / 'k.py'; f.write_text(code); r = subprocess.run([sys.executable, '-B', f], env=os.environ | {'PYTHONPATH': str(TREE)}, capture_output=True, text=True)
        tell('17 ended by force while it copies: what stays', (r.returncode, [p.name[:7] for p in (s / 'recipe').iterdir()], r.stderr[-100:]))
        r = tried(self.keep, s); tell('   the next keep', r[0]); tell('   and then', sorted(p.name[:7] for p in (s / 'recipe').iterdir()))
if __name__ == '__main__': unittest.main(verbosity=0)
