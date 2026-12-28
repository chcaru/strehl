"""Inputs that ought to be refused or said, on made pictures: mix, pieces, first_look."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import importlib.util, os, pathlib, json, tomllib, subprocess, time, numpy as np, tifffile
P = 'C:/strehl-scratch/impl/wt/tb-review-masters/scripts/'; sys.path.insert(0, P); s = importlib.util.spec_from_file_location('tm', P + 'test-bench-masters.py'); T = importlib.util.module_from_spec(s); s.loader.exec_module(T)
from bench import mix, pieces, first_look
class A(T.Case):
    def runTest(self): pass
c = A(); c.setUp(); U, O = c.master('under', T.UNDER, switches={}), c.master('over', T.GOOD); n = [0]
def out(): n[0] += 1; return c.room / f'm{n[0]}'
def t(name, f):
    try: r = f(); print(f'{name}: goes on ->', r, flush=True)
    except Exception as e: print(f'{name}: {type(e).__name__}: {str(e)[:230].replace(str(c.room), "(room)")}', flush=True)
glints = T.Mixes.glints; box = np.zeros((T.HIGH, T.WIDE), np.float32); box[100:200, 100:200] = 1; most = lambda k: (k.touched, k.covered, int(k.mask.max()), 'light at the middle', [np.rot90(tifffile.imread(k.file), 1)[150, 150].round(4).tolist(), T.GOOD[150, 150].round(4).tolist(), T.UNDER[150, 150].round(4).tolist()])
t('a mask of 8 bits that holds 0 and 1', lambda: most(mix(U, O, box.astype(np.uint8), out())))
t('a mask of true and false', lambda: most(mix(U, O, box > 0, out())))
t('a mask in whole numbers 0 to 255, int64', lambda: most(mix(U, O, (box * 255).astype(int), out())))
t('held back with a share of 3', lambda: most(mix(U, O, box, out(), held=[(150, 150, 20, 3, 'why')])))
t('held back with a share of -1', lambda: most(mix(U, O, box, out(), held=[(150, 150, 20, -1, 'why')])))
t('held back with a share that is no number', lambda: most(mix(U, O, box, out(), held=[(150, 150, 20, float('nan'), 'why')])))
t('held back outside the picture', lambda: most(mix(U, O, box, out(), held=[(9150, 150, 20, 0, 'why')])))
def eats(over, under): under *= 0; return np.clip((T.blur(over.max(2), 2) - .2) * 4, 0, 1)
def ate():
    k = mix(U, O, eats, out()); a = np.rot90(tifffile.imread(k.file), 1); m = glints(T.GOOD, T.UNDER)[..., None]; return 'off what it ought to be by', float(np.abs(a - (T.UNDER + (T.GOOD - T.UNDER) * m)).max())
t('a rule that writes into the light it was given', ate)
other = c.master('other', T.GOOD, key={'stack': 'e' * 64})
t('two stacks', lambda: mix(U, other, glints, out())); t('two stacks, with a reason', lambda: mix(U, other, glints, out(), trial='for a look').trial)
bad = T.GOOD.copy(); bad[400, 400] = np.inf; t('a px that is no number', lambda: mix(U, c.master('bad', bad), glints, out(), trial='x'))
none = c.master('none', T.GOOD, record=None); t('no record beside it', lambda: mix(U, none, glints, out())); t('no record, with a reason', lambda: mix(U, none, glints, out(), trial='x'))
k = mix(U, O, glints, out()); t('a mix over a mix', lambda: mix(k, O, box, out()).trial); t('a mix as its file, over a mix', lambda: mix(k.file, O, box, out()).trial)
t('back= of a mask with no pieces object', lambda: tomllib.loads((mix(U, O, box, out(), back=np.zeros(box.shape, bool)).folder / 'master.tiff.made.toml').read_text('utf-8'))['given_back'])
def bare():
    b = np.zeros(box.shape, bool); b[120:140, 120:140] = 1; q = mix(U, O, box, out(), back=b); return q.touched, tomllib.loads((q.folder / 'master.tiff.made.toml').read_text('utf-8'))['given_back']
t('back= as a bare array that takes 400 px away: what the record says', bare)
# killed halfway
code = f"import sys,os; sys.path.insert(0,{P!r}); import numpy as np\nfrom bench import mix\nn=[0]\ndef rule(o,u):\n    n[0]+=1\n    if n[0]==2: os._exit(9)\n    return np.clip(o.max(2),0,1)\nmix(r'{U}',r'{O}',rule,r'{c.room / 'killed'}')"
r = subprocess.run([sys.executable, '-B', '-c', code], env=os.environ); print('killed in its second strip, exit', r.returncode, sorted(p.name if not p.name.startswith('.part') else '.part-…' for p in (c.room / 'killed').rglob('*'))); t('   the same folder again', lambda: mix(U, O, glints, c.room / 'killed'))
class Boom(Exception): pass
def boom(o, u): boom.n = getattr(boom, 'n', 0) + 1; assert boom.n < 2, 'my rule fell'; return np.clip(o.max(2), 0, 1)
t('a rule that falls in its second strip', lambda: mix(U, O, boom, c.room / 'fell')); print('   left:', (c.room / 'fell').exists())
t('pieces: 0 and 1 in 8 bits', lambda: pieces(box.astype(np.uint8))); t('pieces: a piece twice as wide', lambda: pieces(box).back({1: 'x'})); t('pieces: a mask of another size', lambda: pieces(box[:-1], {'a': U}, out()))
# first_look
f = c.master('q', T.GOOD); run = f.with_name('run.json'); j = json.loads(run.read_text()); base = dict(j)
def put(**m): d = {**base, **m}; [d.pop(k) for k, v in m.items() if v == 'gone']; run.write_text(json.dumps(d)); return first_look(f, asked=T.SET)
t('run.json with no hash', lambda: put(master='gone').wrong); t('run.json without capture_unchanged', lambda: (put(capture_unchanged='gone').wrong, first_look(f).unknown)); t('exit "0" as a word', lambda: put(exit='0').wrong)
t('a master of one value', lambda: first_look(c.master('flat', T.GOOD * 0 + .1)).wrong); t('a master that is black', lambda: first_look(c.master('black', T.GOOD * 0)).wrong)
t('asked with True for on', lambda: first_look(f, asked={**T.SET, 'STREHL_PYRAMID_ONE_EXPOSURE': True}).wrong); t('asked with a name that nobody knows', lambda: first_look(f, asked={**T.SET, 'STREHL_NO_SUCH': 'on'}).wrong)
t('the note names a switch that run.json lacks', lambda: 0)
c.doCleanups()
