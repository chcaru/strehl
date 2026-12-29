"""One render by render.fold with BENCH_MEASURED naming a capture of mine; and the questions that lost their hint on the first screen."""
import importlib.util, sys; s = importlib.util.spec_from_file_location('r5', r'G:\strehl-work\tb-review-stackrecipe\r5-probes.py'); R = importlib.util.module_from_spec(s); s.loader.exec_module(R)
import subprocess, os; from pathlib import Path
class P(R.P):
    def test_it(self):
        c, s, home = self.capture('f/one'), self.twin('a'), self.root / 'h'; home.mkdir(); b = R.look.snapshot(c)
        with R.env(BENCH_HOME=home, BENCH_MEASURED=c): got = R.tried(R.render.fold, s, switches={'STREHL_GPU_FOLD': 'off'})
        R.tell('render.fold alone, BENCH_MEASURED = a capture', (R.look.differs(b, R.look.snapshot(c)) or 'as it was', got[:60]))
        for q in ('is this grain or detail', 'how noisy is it here', 'lay my picture beside the single shots', 'compare with the real frames at full size', 'how strong should the finish be', 'make the lines a bit stronger', 'show me a drawing at another strength', 'the dark parts look grainy'):
            r = subprocess.run([sys.executable, '-B', str(R.TREE / 'bench'), q], capture_output=True, encoding='utf-8', errors='replace').stdout; R.tell('screen: ' + q, [l.split()[0] for l in r.splitlines() if l.startswith('  ') and l.strip() and not l.startswith('    ')][:5])
if __name__ == '__main__': R.unittest.main(argv=['x', 'P.test_it'])
