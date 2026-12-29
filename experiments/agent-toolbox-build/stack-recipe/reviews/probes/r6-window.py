"""A file comes into the stack while the last look of a laying reads the shots. TREE_OF names the tree."""
import importlib.util, sys; s = importlib.util.spec_from_file_location('r5', r'G:\strehl-work\tb-review-stackrecipe\r5-probes.py'); R = importlib.util.module_from_spec(s); s.loader.exec_module(R)
from unittest import mock
class P(R.P):
    def test_it(self):
        s = self.twin('a'); snap = R.look.snapshot(s); t = s.stat().st_mtime_ns; real, hit = R.make.sha, []
        def sha(what):
            if not hit and (s / 'recipe/mix').is_dir() and getattr(what, 'suffix', '') == '.ARW': hit.append(1); (s / 'late.ARW').write_bytes(b'x')
            return real(what)
        with mock.patch.object(R.make, 'sha', sha): got = R.tried(R.lay.lay, s, self.laid_out(), 'mix', snap, self.base / 'kept')
        R.tell('a shot comes during the last look', (len(hit), 'the OLD time' if s.stat().st_mtime_ns == t else 'its new time', got[:150]))
if __name__ == '__main__': R.unittest.main(argv=['x', 'P.test_it'])
