"""05636cbd3: an empty folder between two captures as TEMP, old and new; what the calls leave there; and the five other places in the person's temporary folder."""
import importlib.util, os, subprocess, sys; from pathlib import Path; from unittest import mock
s = importlib.util.spec_from_file_location('b', r'G:\strehl-work\tb-review-stackrecipe\r11-b.py'); B = importlib.util.module_from_spec(s); s.loader.exec_module(B)
R, make, bench, look, say = B.R, B.make, B.bench, B.look, B.say
S = r'G:\strehl-work\tb-review-stackrecipe'
class P(R.Case):
    def test_all(self):
        caps = self.root / 'photos'; a, b = R.tree(self.bare, caps / 'one'), R.tree(self.bare, caps / 'two'); e = caps / 'empty'; e.mkdir()
        lib = self.root / 'StrehlCaptures'; R.tree(self.bare, lib / 'one'); (lib / 'empty').mkdir()
        for name, tree in (('cbe3481d5', S + r'\old-cbe3481d5\scripts'), ('8981ffc88', S + r'\old-8981ffc88\scripts'), ('05636cbd3', B.W)):
            code = f'''import sys, os, pathlib; sys.path.insert(0, {tree!r}); from bench import withstack_make as m
for what, p in (("between two captures", {str(e)!r}), ("inside one", {str(a / "empty")!r}), ("the folder that holds them", {str(caps)!r}), ("the same under the name StrehlCaptures", {str(lib / "empty")!r})):
    for n in ("TEMP", "BENCH_HOME"):
        try: m.apart(p, n); g = "TAKEN"
        except m.Refused as w: g = str(w)[:60]
        print(n, what, "|", g)'''
            for l in subprocess.run([sys.executable, '-B', '-c', code], capture_output=True, encoding='utf-8').stdout.splitlines(): say(name, l)
        s = self.copy(self.bare); seen = []; before = R.listing(caps), {p: p.stat().st_mtime_ns for p in (a, b, caps)}; new = make.new_name
        with mock.patch.dict(os.environ, {'TEMP': str(e), 'TMP': str(e), 'BENCH_HOME': str(e)}), mock.patch.object(make, 'new_name', lambda: seen.append(new()) or seen[-1]):
            R.quiet(self.keep, s); R.quiet(bench.run_recipe, s, 'mix', self.root / 'o'); R.quiet(bench.clear_home)
        after = R.listing(caps); say('keep, run and clear with TEMP and BENCH_HOME between the captures', f'{len(seen)} working folders were made there')
        say('  new there afterwards', [k for k in after if k not in before[0]]); say('  gone or changed', [k for k in before[0] if after.get(k, 0) != before[0][k]]); say('  the times of both captures and of the folder that holds them', 'as they were' if before[1] == {p: p.stat().st_mtime_ns for p in before[1]} else 'CHANGED')
if __name__ == '__main__': R.unittest.main(argv=['x', 'P.test_all'])
