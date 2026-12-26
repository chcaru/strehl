"""Point 1 with the author's made-up engine: is it started with the three options? No card, no strehl."""
import os, sys, pathlib, json, re, contextlib, io
sys.path.insert(0, 'G:/strehl-work/tb-review-guards/tree2/scripts')
import importlib.util, unittest
from unittest import mock
sp = importlib.util.spec_from_file_location('tg', 'G:/strehl-work/tb-review-guards/tree2/scripts/test-bench-guards.py'); tg = importlib.util.module_from_spec(sp); sys.modules['tg'] = tg; sp.loader.exec_module(tg)
class A(tg.Guards):
    def runTest(self):
        for w in ('--index-map', '--n-eff-map', '--confidence-map', '--sensor-master'):
            r = self.mine/f'{w}.recipe.toml'; shot = str(self.shots/'made-0001.ARW')
            r.write_text(f'[engine]\narguments = {json.dumps(["--srgb", w, shot])}\n')
            with mock.patch.dict(os.environ, {'BENCH_HOME': str(self.root/'lane')}):
                try: tg.quiet(tg.render.fold, self.shots, recipe=r, program=self.program)
                except BaseException as e: print('  ', w, type(e).__name__, str(e)[-90:])
            began = [json.loads(p.read_text())['words'] for p in self.engine.glob('seen-*')]
            print(w, 'the engine was started with it:', any(w in b and shot in b for b in began))
            for p in self.engine.glob('seen-*'): p.unlink()
unittest.TextTestRunner().run(A())
