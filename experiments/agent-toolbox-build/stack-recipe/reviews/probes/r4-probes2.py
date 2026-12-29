"""Round four, second file: a second name of a datum in the stack, and the mends that the reader proposes, tried."""
import importlib.util; s = importlib.util.spec_from_file_location('r4', r'G:\strehl-work\tb-review-stackrecipe\r4-probes.py'); R = importlib.util.module_from_spec(s); s.loader.exec_module(R)
import os, shutil, sys, unittest; from pathlib import Path
T, lay, make, tell, run, rights, changed, TREE = R.T, R.lay, R.make, R.tell, R.run, R.rights, R.changed, R.TREE
class Q(R.P):
    def test_1_the_second_name(self):
        c = self.capture('f/one'); (c / 'recipe/mix/data').mkdir(parents=True); d = c / 'recipe/mix/data/d.npy'; d.write_bytes(b'datum'); was = rights(c)
        os.environ['BENCH_HOME'] = str(self.root); w = make.fresh(self.root / 'work'); make._shut(w); make._bring(d, w / 'data/d.npy'); tell('1 the datum in the stack has names', d.stat().st_nlink); tell('   its rights, once it lies in a marked folder too', changed(was, rights(c)) or 'as they were')
        code = f"import sys, os; sys.path.insert(0, {str(TREE)!r})\nfrom bench import withstack_make as m\nm._lower()\nos.chdir({str(w)!r})\nfor f in (lambda: open('data/d.npy', 'r+b').write(b'LOWER'), lambda: os.utime('data/d.npy', (1, 1)), lambda: os.chmod('data/d.npy', 0o444), lambda: os.remove('data/d.npy'), lambda: open('new', 'w').write('x')):\n    try: print('done', f())\n    except OSError as e: print(type(e).__name__)"
        tell('1 a lowered process writes it, sets its time, makes it read only, removes its name, makes a new one', run(sys.executable, '-B', '-c', code)); tell('   the datum in the stack', (d.read_bytes(), changed(was, rights(c)) or 'rights as they were', d.stat().st_nlink))
        w2 = make.fresh(self.root / 'work2'); make._bring(d, w2 / 'data/d.npy')
        with open(w2 / 'data/d.npy', 'wb') as f: f.write(b'by anybody else')
        tell('1 any other program writes the name among the temporary files: the datum in the stack', d.read_bytes())
if __name__ == '__main__': unittest.main(verbosity=0)
