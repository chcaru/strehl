"""ONE new window of the green scarab that holds the six pits: 3920,4820, a square of 2000 px. ONLY STARTED BY THE ROOT'S WAITER.

  python -B job2.py run fill-six 27 -- python -u -B fill-six.py
  python -B fill-six.py --dry      starts no program: says what would be started, then that a second start finds the kept window

The recipe is the chosen master's; the kept placement map is handed in. The stack is named by its label: no folder is printed."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import hashlib, json, os, pathlib, shutil, tempfile
P = pathlib.Path('G:/strehl-work/qf-pitplanes'); dry = '--dry' in sys.argv
os.environ.pop('BENCH_LOCKS', None)                              # the waiter holds the card; the bench must not wait for it
os.environ.update(BENCH_PROGRAM='G:/strehl-work/help-run/bin/strehl-main-4abc586fd.exe', BENCH_STORE=str(P / 'store'), BENCH_HOME=str(P / 'home'),
                  LOCALAPPDATA=str(P / 'local'), TEMP=str(P / 'tmp'), TMP=str(P / 'tmp'),
                  BENCH_NEED_GB='22')                            # the waiter has seen its 27 GB; the bench's own look a moment later may not refuse for a small dip
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/qf-pitplanes/scripts')
import bench
bench.PACE['STREHL_READ_AHEAD_MB'] = '512'                       # as the chosen master and the last fills had it: less memory, not a byte of the light
AT, SIZE = (3920, 4820), 2000
SWITCHES = dict(STREHL_GPU_FOLD='on', STREHL_GLINT_LAYER_RING='layer', STREHL_PYRAMID_COARSE_EVIDENCE='relative-contrast', STREHL_SITE_HITS='reject')
stack, placed = json.loads(pathlib.Path('G:/strehl-work/tb3-window/stacks.json').read_text('utf-8'))['green-scarab']
sha = lambda f: hashlib.sha256(pathlib.Path(f).read_bytes()).hexdigest()
chosen = json.loads(pathlib.Path('G:/strehl-work/qf-c27/masters/green-scarab/ring-floor-hits/run.json').read_text('utf-8'))
if chosen['set'] != {k: v for k, v in SWITCHES.items() if k != 'STREHL_GPU_FOLD'}: sys.exit('NOT STARTED: the chosen master has other switches')
if chosen['map_sha256'] != sha(placed): sys.exit("NOT STARTED: the map is not the chosen master's")
if not sha(os.environ['BENCH_PROGRAM']).startswith('43e1eafc4e02'): sys.exit('NOT STARTED: another program')
call = lambda store: bench.window(stack, at=AT, size=SIZE, store=store, map=placed, switches=SWITCHES, turn=1)


def told(w):
    x, y, a, b = bench._upright(w._rect, w._size, w.turn)
    print(f'kept window {w.folder}: judged {w.shape[1]} x {w.shape[0]} from {w.where(0, 0)}; kept x {x} to {x + a}, y {y} to {y + b}; {len(w.numbers)} planes; '
          f'{sum(f.stat().st_size for f in w.folder.iterdir()) / 1e9:.1f} GB; build {w.build[:12]}; fold recipe {w.recipe}; '
          f'filled under { {k: v for k, v in w.about["switches"].items() if ":" not in v and "/" not in v} }; up to {w.worst} DN from the whole render at the place; finish.json {(w.folder / "finish.json").is_file()}', flush=True)


if not dry:
    told(call(P / 'store')); sys.exit(0)

hide = lambda s: str(s).replace(str(pathlib.Path(stack).resolve()), '<the stack>').replace(str(stack), '<the stack>')
class Would(Exception): pass
def run(cmd, env, log, tell=None):
    print('it would start: ' + ' '.join(hide(pathlib.Path(c).name if i == 0 or str(c).endswith('.tiff') else c) for i, c in enumerate(cmd)))
    print('  with ' + ' '.join(f'{k}={v if ":" not in v else "<own folder>/" + pathlib.Path(v).name}' for k, v in sorted(env.items()) if k.startswith('STREHL_')))
    m = env['STREHL_WARPMAP']; print(f'  its map is a copy with the chosen map\'s sum: {sha(m) == chosen["map_sha256"]}; BENCH_LOCKS set: {"BENCH_LOCKS" in os.environ}'); raise Would
bench._run = run
if list((P / 'store').glob('asked/*.json')): print('NOTE: the real store has notes already; a real start may find its window')
t = pathlib.Path(tempfile.mkdtemp(prefix='dry-', dir=P / 'tmp'))
try:
    os.environ['BENCH_NEED_GB'] = '1'                            # so that the dry run reaches the command on a busy PC
    try: call(t); sys.exit('DRY: WRONG, nothing would have been started')
    except Would: pass
    # A second start. A kept window stands in for the new one (its big files by hard link), under the note that THIS call asks for.
    old, name = pathlib.Path('G:/strehl-work/tb3-window/store3/0d51e8906c6fe35784abf9c0'), 'stand-in'
    (t / name).mkdir(); [os.link(f, t / name / f.name) for f in old.iterdir()]
    seen = []
    noted = bench._noted
    def spy(note): seen.append(note); return noted(note)
    bench._noted = spy
    try: call(t)
    except Would: pass
    bench._write(seen[0], dict(kept=name, stack=str(stack), place=[AT[0] - SIZE // 2, AT[1] - SIZE // 2, SIZE, SIZE], worst=0.0))
    try: w = call(t); print(f'second start: found {w.folder.name}, {len(w.numbers)} planes, and started nothing')
    except Would: sys.exit('DRY: WRONG, the second start would render again')
    bench._write(seen[0], dict(kept='gone', stack=str(stack), place=[0, 0, 0, 0], worst=0.0))
    try: call(t); sys.exit('DRY: WRONG')
    except Would: print('must fail, and does: with the window gone from the store it would render')
finally:
    shutil.rmtree(t, ignore_errors=True)
print('DRY: nothing was started')
