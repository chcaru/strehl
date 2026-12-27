"""The ONE fill of the lane: a kept window of the green scarab under the new whole master's own six switches, for the restoration's
kernels that such a render designs. The engine reads the whole stack, as for whole-on.py, and leaves them in the window's finish.json.

    python -B fill-on.py --dry       checks program, placement, switches and room, and forecasts; renders nothing, takes no lock
    python -B fill-on.py --trial     the same call on the bench's small drawn stack: proves the call, not the kernels
    python -B fill-on.py             the fill, for the root

It runs from the lane's checkout. BENCH_LOCKS must name the PC's lock folder; BENCH_NEED_GB must not be set; no lock may be held round it.
BENCH_SPARE_GB, TEMP and TMP are the root's to choose. BENCH_HOME, BENCH_STORE, BENCH_LANE and BENCH_PROGRAM it sets by itself.
It prints labels, switches and fingerprints, never where the shots lie; what it keeps on this disk does hold that."""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard                                                                 # noqa: E402
memguard.limit(4)
import hashlib, json, os, pathlib, re, shutil                                   # noqa: E401,E402

G, TREE = pathlib.Path('G:/strehl-work/qf-scarabglints'), pathlib.Path('C:/strehl-scratch/impl/wt/qf-scarabglints')
PROGRAM, IS = pathlib.Path('G:/strehl-work/help-run/bin/strehl-main-6fb285dc6.exe'), '5ab563decc18fbb9afd7'
NEW = G / 'whole/green-scarab/hand-95ed0a4e8999-5ab563decc18-99f1f078-95ed'     # the new whole master's folder: read only
LABEL, MAP, STORE = 'green-scarab', '99f1f078922988c7', G / 'fill'
AT, SIZE = (3913, 1840), 800                                                    # the place of scarab-3, as it is kept under today's switches
SIX = {'STREHL_GLINT_LAYER_RING': 'layer', 'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast', 'STREHL_SITE_HITS': 'reject', 'STREHL_GLINT_LAYER_CONSERVE': '3',
       'STREHL_PYRAMID_ONE_EXPOSURE': 'on', 'STREHL_SITE_LIFT_DETAIL': 'whole'}
for d in (STORE, G / 'home', G / 'trial-store'):
    d.mkdir(parents=True, exist_ok=True)
os.environ |= {'BENCH_HOME': str(G / 'home'), 'BENCH_STORE': str(STORE), 'BENCH_LANE': 'qf-scarabglints', 'BENCH_PROGRAM': str(PROGRAM), 'PYTHONDONTWRITEBYTECODE': '1'}
sys.path.insert(0, str(TREE / 'scripts'))
import bench                                                                    # noqa: E402
from bench import pace, render, whole                                           # noqa: E402

sha = lambda p: hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
ran = json.loads((NEW / 'run.json').read_text('utf-8'))
fills = bench.RENDER | bench.PACE | SIX                                          # what the bench's fill sets; what the render set beside it touches no px
beside = {k: v for k, v in ran['switches'].items() if fills.get(k) != v}
if beside.keys() - {'STREHL_UI_PROGRESS', 'STREHL_CACHE_DIR', 'STREHL_HIGHLIGHT_REPORT', 'STREHL_WARPMAP'} or fills.keys() - ran['switches'].keys():
    raise SystemExit('the bench would fill under other switches than the new master was made with: nothing was filled')
if not sha(PROGRAM).startswith(IS) or not ran['key']['program'].startswith(IS):
    raise SystemExit('the program is another one: nothing was filled')
stack, placed = json.loads(pathlib.Path('G:/strehl-work/tb3-window/stacks.json').read_text('utf-8'))[LABEL]
if not sha(placed).startswith(MAP) or not ran['key']['map'].startswith(MAP):
    raise SystemExit('the placement map is another one: nothing was filled')
render.marks(SIX)
said = lambda log: [' '.join(line.split()) for line in dict.fromkeys(pathlib.Path(log).read_text('utf-8', errors='replace').splitlines())
                    if re.search(r'target Gaussian sigma|^\s+[RGB]: cutoff|^detail  ', line)]
print('program', IS, '| placement', MAP, '| switches', SIX, '| the same as the new master\'s', flush=True)
if '--trial' in sys.argv:
    m = bench.made_stack(); w = bench.window(m.stack, at=m.places['pit'], size=200, store=G / 'trial-store', switches=SIX, program=PROGRAM)
    store = G / 'trial-store'
elif '--dry' in sys.argv:
    cost = whole.foretell(stack, bench.RENDER | SIX); disk = whole.window_gb(SIZE, cost.planes)
    print(f'it would fill {SIZE} px round {AT[0]},{AT[1]} (scarab-3) in {STORE}\nforecast: {whole.words(cost)}; it begins when the PC can promise {cost.room:.0f} GB and {cost.free:.0f} GB are free '
          f'(now {pace.room()[0]:.0f} and {pace.available():.0f}); the window takes about {disk:.0f} GB, {disk + 3:.0f} must be free, {shutil.disk_usage(STORE).free / 1e9:.0f} are')
    print('BENCH_LOCKS:', os.environ.get('BENCH_LOCKS') or 'NOT SET, the root must', '| BENCH_NEED_GB:', os.environ.get('BENCH_NEED_GB') or 'not set, right', '| BENCH_SPARE_GB:', os.environ.get('BENCH_SPARE_GB') or 'not set: 8',
          '| the shots are there:', pathlib.Path(stack).is_dir(), '| the new master\'s log names', len(said(NEW / 'render.log')), 'lines of its restoration')
    raise SystemExit
else:
    if not os.environ.get('BENCH_LOCKS') or os.environ.get('BENCH_NEED_GB'):
        raise SystemExit('set BENCH_LOCKS to the lock folder, and leave BENCH_NEED_GB unset: nothing was filled')
    store, w = STORE, bench.window(stack, at=AT, size=SIZE, store=STORE, map=placed, switches=SIX, program=PROGRAM)
log = store / 'fill-on.log'
if (store / 'last-fill.log').exists():
    shutil.copyfile(store / 'last-fill.log', log)
r = json.loads((w.folder / 'finish.json').read_text('utf-8')); k = r['restoration']
print('kept in', w.folder, '| up to', w.worst, 'DN from its own render | placement in it', str(json.loads((w.folder / 'window.json').read_text('utf-8')).get('map_sha256'))[:16], '| subject', r['subject'],
      '| kernels of radius', [q['radius'] for q in k['Kernels']] if isinstance(k, dict) else k)
if '--trial' not in sys.argv:
    a, b = said(log), said(NEW / 'render.log')
    print('its restoration is', 'THE SAME as the new master\'s, line for line' if a and a == b else 'ANOTHER ONE than the new master\'s', *a, sep='\n   ')
