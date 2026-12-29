"""What Python itself tells of every write into a stack while a recipe is kept and run: in the process of the calls. TREE_OF names another tree."""
import importlib.util, os, sys, shutil
s = importlib.util.spec_from_file_location('p', r'G:\strehl-work\tb-review-stackrecipe\r5-probes.py'); p = importlib.util.module_from_spec(s); s.loader.exec_module(p)
class Q(p.P):
    def test_it(self):
        s = self.twin('a'); (s / 'mine.txt').write_text('mine'); at, heard, on = os.path.normcase(str(s)), [], [1]
        def hook(event, given):
            if not on or event not in ('open', 'os.remove', 'os.rename', 'os.link', 'os.symlink', 'os.mkdir', 'os.rmdir', 'os.utime', 'os.chmod', 'os.truncate', 'shutil.rmtree', '_winapi.CopyFile2', '_winapi.CreateJunction', 'sqlite3.connect'): return
            if event == 'open' and not (set(given[1] or '') & set('wax+') or (given[2] or 0) & (os.O_WRONLY | os.O_RDWR | os.O_CREAT)): return
            if any(os.path.normcase(os.path.abspath(os.fsdecode(g))).startswith(at) for g in given[:2] if isinstance(g, (str, bytes, os.PathLike))): heard.append((event, os.path.basename(str(given[0]))))
        sys.addaudithook(hook); got = p.tried(self.keep, s); run = p.tried(p.bench.run_recipe, s, 'mix', self.root / 'o'); on.clear()
        p.tell('heard in the process of the calls: changes in the stack', (heard or 'none', got[:60], run[:30]))
p.unittest.main(argv=['x', 'Q.test_it'])
