# race.py: the test of the whole jobs that failed once. The made engine is slow, so that the big one's look falls into the turn of the other.
import importlib.util, os, sys, unittest; from unittest import mock
P = r'C:\strehl-scratch\impl\wt\tb-review-finish2\scripts\test-bench-whole.py'
s = importlib.util.spec_from_file_location('wholeset', P); m = importlib.util.module_from_spec(s); sys.modules['wholeset'] = m; s.loader.exec_module(m)
class Race(m.Whole):
    def test_as_it_stands(self):
        (self.engine / 'slow').write_text('3')
        big = self.child('pace.room = lambda: (30., 200.)\n' + m.WINDOW, self.shots, 8); self.until(lambda: m.pace.wholes(self.locks))
        with mock.patch.dict(os.environ, BENCH_NEED_GB='12'), mock.patch.object(m.pace, 'room', lambda: (30., 200.)): said, got = self.wait_for(lambda: self.window(24), 30)
        print('\nIN THE PROCESS THAT STARTED THE BIG ONE: got', got is not None, 'big', big.poll(), [l.strip()[:330] for l in big.said if 'Inside' in l or 'held by' in l])
    def test_beside_it(self):
        (self.engine / 'slow').write_text('3')
        big = self.child('pace.room = lambda: (30., 200.)\n' + m.WINDOW, self.shots, 8); self.until(lambda: m.pace.wholes(self.locks))
        two = self.child('pace.room = lambda: (30., 200.)\n' + m.WINDOW, self.shots, 24, BENCH_NEED_GB='12'); self.done(two)
        print('\nIN A PROGRAM BESIDE IT: done', two.returncode, 'big', big.poll())
S = unittest.TestSuite(Race(n) for n in ('test_as_it_stands', 'test_beside_it')); unittest.TextTestRunner(verbosity=1).run(S)
