"""The mixer on inputs that must fail, and on one that must pass: python -B test-mix.py          made inputs and kept windows only
`stand-in`: the cure's whole master with the windows' own fold laid into the three windows. It stands for the master that is not there yet; kept in tmp/ for pieces.py."""
import sys
CRASH = sys.argv[1:2] == ['--crash']
from base import *
import importlib, json, shutil, subprocess                                      # noqa: E401
import tifffile
import hand, mask as M                                                          # noqa: E401
os.environ['BENCH_HOME'] = str(G / 'tmp' / 'home')                              # never the home of the queued render
from bench import render
X = importlib.import_module('mix-whole'); T = G / 'tmp' / 'test'
NOTE = {'marks': ['NOT CLEARED'], 'owed': ['a made cure']}


def must(what, f, refuse=True):
    try:
        f(); print(('WRONG, it was taken: ' if refuse else 'taken, as it must be: ') + what)
    except SystemExit as e:
        print(('refused: ' if refuse else 'WRONG, refused: ') + what + ' ->', str(e)[:330], flush=True)


def pair(d, spoil=None):
    """A small made pair with a smeared glint in every strip."""
    d.mkdir(parents=True, exist_ok=True); r = np.random.default_rng(1); c = (r.random((1400, 900, 3)) * .05).astype(np.float32); o = c.copy()
    for y in range(100, 1400, 200):
        o[y:y + 10, 300:310] = 1.2; c[y - 5:y + 15, 295:315] = .5
    for name, v in (('on', o), ('cure', c)):
        if spoil and spoil[0] == name:
            v[spoil[1]] = spoil[2]
        (d / name).mkdir(exist_ok=True); tifffile.imwrite(d / name / 'master.tiff', v, photometric='rgb'); (d / name / 'result.depth.tif').write_bytes(b'depth')
        (d / name / 'master.tiff.made.toml').write_text('marks = ["NOT CLEARED"]\nowed = ["a made one"]\n')
    return d / 'on/master.tiff', d / 'cure/master.tiff', d / 'mixed', o, c


if CRASH:                                                                       # a child that dies in the third strip, as when the power goes
    n, rule = [0], M.rule

    def dies(*a):
        n[0] += 1
        return os._exit(9) if n[0] == 3 else rule(*a)
    M.rule = dies; d = pathlib.Path(sys.argv[2]); X.make(d / 'on/master.tiff', d / 'cure/master.tiff', d / 'mixed', NOTE); sys.exit()

shutil.rmtree(T, ignore_errors=True); T.mkdir(parents=True)
print('## 1. px that are no number')
for k, spoil in enumerate((('on', np.s_[700, 300:340], np.nan), ('cure', np.s_[5, 5, 1], np.inf))):
    a, b, out, *_ = pair(T / f'n{k}', spoil); must(f'{spoil[0]} with {spoil[2]}', lambda: X.make(a, b, out, NOTE)); print('   a master.tiff was left:', (out / 'master.tiff').exists())
a, b, out, *_ = pair(T / 'n2', ('on', np.s_[700, 303], np.nan)); keep, X.numbers = X.numbers, lambda f: 0
must('the same, if the first look had missed it: found in the mix', lambda: X.make(a, b, out, NOTE)); X.numbers = keep; print('   left in the folder:', [p.name for p in out.iterdir()])

print('## 2. a crash'); a, b, out, o, c = pair(T / 'crash')
print('the child ended with', subprocess.run([sys.executable, '-B', __file__, '--crash', str(T / 'crash')]).returncode, '; in the folder:', [p.name for p in out.iterdir()], '; a master.tiff:', (out / 'master.tiff').exists())
must('the next run', lambda: X.make(a, b, out, NOTE), refuse=False); m = M.rule(o, c); got = tifffile.imread(out / 'master.tiff'); print('   it is whole: px off the mix in one piece', int((got != M.mix(o, c, m)).any(-1).sum()), '; in the folder:', sorted(p.name for p in out.iterdir()))
must('a run over a master that is there', lambda: X.make(a, b, out, NOTE))

print('## 3. the record: a real one, of the bench\'s small drawn stack with the same switches'); r = render.fold(str(bench.made_stack().stack), program=X.PROGRAM_IS and PROGRAM, switches=X.ASKED, out=T / 'drawn'); real = pathlib.Path(r['folder'])
must('its own record', lambda: X.named(real / 'master.tiff', placed=None), refuse=False)
toml, run = (real / 'master.tiff.made.toml').read_text('utf-8'), json.loads((real / 'run.json').read_text('utf-8'))


def other(what, toml=toml, run=run, spoil=False, placed=None):
    d = T / 'other'; shutil.rmtree(d, ignore_errors=True); d.mkdir(); shutil.copyfile(real / 'master.tiff', d / 'master.tiff'); (d / 'master.tiff.made.toml').write_text(toml, 'utf-8'); (d / 'run.json').write_text(json.dumps(run), 'utf-8')
    if spoil:
        with open(d / 'master.tiff', 'r+b') as f: f.seek(-8, 2); f.write(b'\0\0\0\1')
    must(what, lambda: X.named(d / 'master.tiff', placed=placed))


sw = lambda **k: run | {'switches': {n: v for n, v in (run['switches'] | k).items() if v is not None}}
other('one px of the file is another', spoil=True); other('the placement of another stack', placed=X.MAP_IS)
other('the record names PITS too', toml=toml.replace('owed = [', 'owed = ["STREHL_PYRAMID_PITS = two-reads: x", '))
other('the record names sizes, not whole', toml=toml.replace('DETAIL = whole', 'DETAIL = sizes')); other('a further switch that owes nothing, only in run.json', run=sw(STREHL_RESTORE_GLINTS_CAP='16'))
other('one exposure not set in run.json', run=sw(STREHL_PYRAMID_ONE_EXPOSURE=None)); other('a render that was stopped', run=run | {'stopped': 'after 15 minutes'})

print('## 4. another merge: all figures and both lists of numbers'); must("today's whole master", lambda: X.lie(MASTER['today']))
if len(sys.argv) > 1:                                                           # the one master that was ruled on: itself, and itself but for one px
    one = pathlib.Path(sys.argv[1]); f = T / 'one' / 'master.tiff'; f.parent.mkdir(); shutil.copyfile(one, f); shutil.copyfile(one.with_name('render.log'), f.with_name('render.log'))
    with open(f, 'r+b') as h: h.seek(-8, 2); h.write(b'\0\0\0\1')
    must('the ruled master with one px changed', lambda: X.lie(f)); must('the ruled master', lambda: X.lie(one), refuse=False); print('   ', X.lie(one)[:60])
    a, b, out, *_ = pair(T / 'trial'); must('a trial into a folder that does not say so', lambda: X.make(a, b, out, NOTE, trial='x')); must('and into one that does', lambda: X.make(a, b, out.with_name('mixed-TRIAL'), NOTE, trial='x'), refuse=False)
    g = np.zeros((1400, 900), bool); g[90:120] = True; X.make(a, b, T / 'g-TRIAL', NOTE, trial='x', gone=g, back=['made']); c = tifffile.imread(b); n = tifffile.imread(T / 'g-TRIAL/master.tiff'); print('    a piece given back holds the cure:', bool((n[90:120] == c[90:120]).all()), '; the next one the mix:', bool((n[300:310, 300:310] != c[300:310, 300:310]).all())); print('   ', [l for l in (T / 'g-TRIAL/master.tiff.made.toml').read_text().splitlines() if l.startswith(('marks', 'trial', 'given'))]); f.unlink()
    if '--short' in sys.argv: sys.exit()

print('## 5. the whole way on the stand-in'); S = G / 'tmp' / 'stand-in'; shutil.rmtree(S, ignore_errors=True); shutil.rmtree(G / 'tmp' / 'mixed', ignore_errors=True); S.mkdir(); on = S / 'master.tiff'; shutil.copyfile(MASTER['cure'], on)
up = np.rot90(tifffile.memmap(on, mode='r+'), 1)
for name in ('scarab-1', 'scarab-2', 'scarab-3'):
    w = arms.place(name, 256); x0, y0 = w.where(0, 0); up[y0:y0 + w.shape[0], x0:x0 + w.shape[1]] = np.load(G / 'out' / f'both2-{name}.npy', mmap_mode='r')
up.base.flush() if hasattr(up.base, 'flush') else None; del up; is_ = X.sha(on); was = X.sha(real / 'master.tiff')
(S / 'master.tiff.made.toml').write_text(toml.replace(was, is_), 'utf-8'); (S / 'run.json').write_text(json.dumps(run | {'master': is_}), 'utf-8'); shutil.copyfile(MASTER['cure'].with_name('render.log'), S / 'render.log')
must('its record', lambda: X.named(on, placed=None), refuse=False); must('its light', lambda: X.lie(on), refuse=False)
final, touched, covered = X.make(on, MASTER['cure'], G / 'tmp' / 'mixed', NOTE, hand.HELD); print(f'mixed: {touched} px touched, {touched / (9504 * 6336):.2%} of the frame')
for name in ('scarab-1', 'scarab-2', 'scarab-3'):
    w = arms.place(name, 256); x0, y0 = w.where(0, 0); h, wd = w.shape; o, c = np.load(G / 'out' / f'both2-{name}.npy'), strip(MASTER['cure'], y0, x0, h, wd); i, j = np.mgrid[y0:y0 + h, x0:x0 + wd]
    want, plain = M.mix(o, c, hand.less(M.rule(o, c), j, i)), M.mix(o, c, M.rule(o, c)); e = np.s_[M.REACH:-M.REACH, M.REACH:-M.REACH]; got = strip(final, y0, x0, h, wd)[e]; off = np.abs(got - want[e]).max(-1); b = np.argwhere(np.abs(got - plain[e]).max(-1) > 1e-5)
    print(f'{name}: px off the window\'s own mix by over 0.00001: {int((off > 1e-5).sum())}, the most {off.max():.1e} (blurs of a turned file round otherwise); off the mix without the place held by hand {len(b)}' + (f', all within {np.hypot(b[:, 1] + M.REACH + x0 - 3240, b[:, 0] + M.REACH + y0 - 2706).max():.1f} px of 3240,2706' if len(b) else ''))
