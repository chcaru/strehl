"""Round three, second file: ends inside the laying, the store's gaps, and the control for the network road."""
import importlib.util; s = importlib.util.spec_from_file_location('r3', r'G:\strehl-work\tb-review-stackrecipe\r3-probes.py'); R = importlib.util.module_from_spec(s); s.loader.exec_module(R)
import ctypes, json, os, shutil, sys, unittest; from pathlib import Path; from unittest import mock
T, lay, make, bench, tell, tried, run, TREE = R.T, R.lay, R.make, R.bench, R.tell, R.tried, R.run, R.TREE
class Q(T.Case):
    def test_1_ends_inside_the_laying(self):
        code = "import sys, os, json, pathlib; sys.path.insert(0, {t!r})\nfrom bench import withstack_lay as lay\n{plant}\nlay.lay(pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), 'mix', json.loads(pathlib.Path(sys.argv[3]).read_text()), sys.argv[4])"
        for i, (what, plant) in enumerate((('when only the folder recipe is there', "lay.pathlib.Path.write_text = lambda *a, **k: os._exit(9)"), ('before the copy', "lay.shutil.copytree = lambda *a, **k: os._exit(9)"),
                ('in the middle of the copy', "real, n = lay.shutil.copy2, [0]\ndef f(*a, **k):\n    n[0] += 1\n    n[0] == 4 and os._exit(9)\n    return real(*a, **k)\nct = lay.shutil.copytree\nlay.shutil.copytree = lambda a, b, *r, **k: ct(a, b, copy_function=f, dirs_exist_ok=True)"),
                ('before the rename', "real = os.rename\nlay.os.rename = lambda *a: os._exit(9)"), ('after the rename, before the time', "lay.os.utime = lambda *a, **k: os._exit(9)"))):
            s = Path(shutil.copytree(self.bare, self.root / f's{i}' / T.NAMED)); os.utime(s, (1.6e9, 1.6e9)); before = lay.snapshot(s); (self.root / 'b.json').write_text(json.dumps(before)); (self.base / 'kept/laying.json').unlink(missing_ok=True)
            r = run(sys.executable, '-B', '-c', code.format(t=str(TREE), plant=plant), s, self.laid, self.root / 'b.json', self.base / 'kept'); d = lay.differs(before, lay.snapshot(s))
            other = tried(bench.keep_recipe, Path(shutil.copytree(self.bare, self.root / f'o{i}' / T.NAMED))); look = tried(bench.run_recipe, s)
            got = tried(bench.keep_recipe, s); e = lay.differs(before, lay.snapshot(s))
            tell('1 ended ' + what, f'{r[0]} {r[1][-60:] if r[0] != 9 else ""}, changed {len(d)}, time {"NOW" if "." in d else "as it was"} | next call: changed {len(e)}, time {"another" if "." in e else "as it was"}')
            if i == 2: tell('   a call on another stack says', other[1].splitlines()[:1]); tell('   a look at this one says', look)
    def test_2_the_store(self):
        s = self.copy(self.bare); tell('2 keep', tried(self.keep, s)); k = self.root / 'k'; shutil.copytree(self.base / 'kept', k)
        with mock.patch.dict(os.environ, BENCH_KEPT=str(k)):
            tell('2 a look, all there', tried(bench.run_recipe, s, 'mix'))
            [shutil.rmtree(p) for p in k.iterdir() if len(p.name) == 64]
            tell('2 a look, the Strehl gone', tried(bench.run_recipe, s, 'mix')); tell('2 a look at the whole stack', tried(bench.run_recipe, s)); tell('2 a run, the Strehl gone', tried(bench.run_recipe, s, 'mix', self.root / 'out'))
            shutil.rmtree(k / 'python', True); tell('2 a look, packages gone too', tried(bench.run_recipe, s, 'mix'))
        with mock.patch.dict(os.environ, BENCH_KEPT=str(self.root / 'none')): tell('2 a look, no store', tried(bench.run_recipe, s, 'mix'))
    def test_3_the_network_road(self):
        c = self.root / 'far'; c.mkdir(); (self.root / 'x').write_bytes(b'1'); unc = '\\\\localhost\\' + str(c)[0] + '$' + str(c)[2:]
        tell('3 control: this process, not lowered, writes there by the network', (ctypes.windll.kernel32.CopyFileW(str(self.root / 'x'), unc + '\\m', 0), os.listdir(c)))
        code = f"import sys, ctypes; sys.path.insert(0, {str(TREE)!r})\nfrom bench import withstack_make as m\nm._lower()\nfor to in ({unc!r}, {str(c)!r}): print(ctypes.windll.kernel32.CopyFileW({str(self.root / 'x')!r}, to + chr(92) + 'l', 0), ctypes.windll.kernel32.GetLastError())"
        tell('3 the same after _lower, by the network and by its own path', (run(sys.executable, '-B', '-c', code), os.listdir(c)))
if __name__ == '__main__': unittest.main(verbosity=0)
