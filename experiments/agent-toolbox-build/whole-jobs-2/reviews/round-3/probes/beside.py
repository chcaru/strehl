"""Point 3: real programs under another name beside attend(beside=). ids are those of the handles that this script holds."""
from base import *
import shutil, threading
class P(T.Whole):
    def test_it(self):
        attend = sys.modules['bench.attend'].attend; exe = self.root / 'plant-ld.exe'; shutil.copyfile(sys._base_executable, exe)
        for d in Path(sys.base_prefix).glob('*.dll'): shutil.copyfile(d, self.root / d.name)
        for k, (what, code) in enumerate({'lies still': 'import time; time.sleep(60)', 'computes 1 s of 5': 'import time\nwhile 1:\n t=time.time()\n while time.time()-t<1: pass\n time.sleep(4)',
                           'takes and gives 700 MB': 'import time\nwhile 1:\n x=bytearray(700<<20); time.sleep(3); del x; time.sleep(3)'}.items()):
            p = self.start([exe, '-c', code], PYTHONHOME=sys.base_prefix); time.sleep(2)
            with mock.patch.object(pace, 'IDLE_S', 8), mock.patch.object(pace, 'IDLE_LOOK_S', 2), contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                try: attend(lambda: self.window(8 + 16 * k), hours=15 / 3600, beside=['plant-ld']); got = 'started'
                except pace.TooLate as e: got = 'waited, and gave up'
            say(f'beside one that {what}:', got, '| it lives', p.poll() is None); p.kill(); p.wait()
go(P, 'test_it')
