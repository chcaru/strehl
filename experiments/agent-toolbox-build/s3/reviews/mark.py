"""mark.py: attacks on the mark's record, with the bench's own writer and no program. (1) a place's merge handed in twice to one
file: a master whose record already has `handed`. (2) the copy of a merge that numpy makes. (3) a merge as the whole render.
First unpack `scripts` of 011bc1249 into at-head2 beside this file."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import pathlib, tempfile, tomllib, types
sys.path.insert(0, 'G:/strehl-work/tb-review-s3/at-head2/scripts')
import numpy as np
from bench import develop as _; import importlib
D = importlib.import_module('bench.develop'); R = importlib.import_module('bench.rule')
t = pathlib.Path(tempfile.mkdtemp(dir='G:/strehl-work/tb-review-s3')); f = t / 'x.tiff'; f.write_bytes(b'a picture')
one, two = types.SimpleNamespace(marks=['a merge by a rule, bounds 111', 'not timed', 'not cleared']), types.SimpleNamespace(marks=['a merge handed in', 'not timed', 'not cleared'])
D._say_handed(f, one)
print('once:', tomllib.loads(D._record(f).read_text())['handed'])
D._say_handed(f, two)
try: print('twice:', tomllib.loads(D._record(f).read_text())['handed'])
except Exception as e: print('twice: the record can no longer be read:', type(e).__name__, e)
merge = types.SimpleNamespace(light=np.zeros((2, 2, 3)), rule={'functions': ['bounds'], 'sha256': 'ab' * 32, 'placebo': 24, 'marks': ['not timed', 'not cleared']})
print('a merge:', R.marks_of_light(merge, False)); print('its own bytes as the whole:', R.marks_of_light(merge, True))
print('an array:', R.marks_of_light(merge.light.copy(), False), '| an array that is the whole render:', R.marks_of_light(merge.light, True))
import shutil; shutil.rmtree(t)
