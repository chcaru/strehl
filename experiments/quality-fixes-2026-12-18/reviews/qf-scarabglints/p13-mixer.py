"""`lie` with the exception, on the ruled master, with the exception taken out, and on a master with one px changed. Nothing is mixed; my folders."""
from rv import *
import types, shutil, importlib.util as _u
T = R / 'made'; shutil.rmtree(T, ignore_errors=True); (T / 'one').mkdir(parents=True); NEW = next((HIS.parent / 'whole/green-scarab').glob('hand-*')) / 'master.tiff'
b = types.ModuleType('base'); b.__dict__.update(np=np, pathlib=pathlib, cv2=cv2, bench=bench, HERE=LANE, G=HIS.parent, MASTER=MASTER, strip=cut, arms=types.SimpleNamespace(place=lambda n, o: inner(n, o)), sys=types.SimpleNamespace(argv=['x']))
hs = _u.spec_from_file_location('hand', LANE / 'hand.py'); hm = _u.module_from_spec(hs); hs.loader.exec_module(hm); sys.modules.update(base=b, mask=M, hand=hm)
X = types.ModuleType('mixwhole'); X.__file__ = str(LANE / 'mix-whole.py'); exec(compile((LANE / 'mix-whole.py').read_text('utf-8'), 'mix-whole.py', 'exec'), X.__dict__)
def ran(l, f):
    try: print(l, '-> went through:', repr(f())[:90], flush=True)
    except BaseException as why: print(l, '-> refused:', str(why)[:150], flush=True)
print('exceptions:', [k for k in X.RULED]); ran('the ruled master', lambda: X.lie(NEW)); keep = dict(X.RULED); X.RULED.clear(); ran('the same, exception taken out', lambda: X.lie(NEW)); X.RULED.update(keep)
f = T / 'one/master.tiff'; shutil.copyfile(NEW, f); h = open(f, 'r+b'); h.seek(-8, 2); h.write(b'\0\0\0\1'); h.close(); ran('one px changed', lambda: X.lie(f)); ran("today's master", lambda: X.lie(MASTER['today']))
ran('the trial into a folder that does not say TRIAL', lambda: X.make(f, f, T / 'mixed', {}, trial='x')); print('a mix was left:', (T / 'mixed').exists()); shutil.rmtree(T)
