"""The ONE whole render of the lane: the green scarab with one exposure `on` and the sites' differences
kept `whole` (against the net of 2 px beside glints) in place of the pit cure, all else as in the cure's whole master.

    python -B whole-on.py --dry       checks program, placement, switches and room; renders nothing, takes no lock
    python -B whole-on.py --trial     the same call on the bench's small drawn stack: proves the call, not the picture
    python -B whole-on.py             the render, for the root, when lanes may render whole stacks again

It runs from the lane's checkout. BENCH_LOCKS must name the PC's lock folder and BENCH_NEED_GB must not be set; no lock may be held round it. It
sets BENCH_HOME and BENCH_LANE by itself. It prints labels, switches and fingerprints, never where the shots lie; `run.json` and `render.log`
beside the master do hold that, so they stay on this disk."""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard                                                                 # noqa: E402
memguard.limit(2.5)
import hashlib, json, os, pathlib                                               # noqa: E401,E402

G, TREE = pathlib.Path('G:/strehl-work/qf-scarabglints'), pathlib.Path('C:/strehl-scratch/impl/wt/qf-scarabglints')
PROGRAM, IS = pathlib.Path('G:/strehl-work/help-run/bin/strehl-main-6fb285dc6.exe'), '5ab563decc18fbb9afd7'
CURE = pathlib.Path('G:/strehl-work/qf-pitcard/whole/scarab-cure3')
LABEL, MAP = 'green-scarab', '99f1f078922988c7'                                 # the placement of the chosen master and of the cure's
os.environ |= {'BENCH_HOME': str(G / 'home'), 'BENCH_STORE': str(G / 'store'), 'BENCH_LANE': 'qf-scarabglints', 'PYTHONDONTWRITEBYTECODE': '1'}
sys.path.insert(0, str(TREE / 'scripts/bench'))
import render                                                                   # noqa: E402

sha = lambda p: hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
theirs = json.loads((CURE / 'run.json').read_text('utf-8'))['set']
switches = {k: v for k, v in theirs.items() if k != 'STREHL_PYRAMID_PITS'} | {'STREHL_PYRAMID_ONE_EXPOSURE': 'on', 'STREHL_SITE_LIFT_DETAIL': 'whole'}
if theirs.get('STREHL_PYRAMID_PITS') != 'two-reads' or len(switches) != len(theirs) + 1:
    raise SystemExit('the cure is not what this script was written for: nothing was rendered')
if not sha(PROGRAM).startswith(IS):
    raise SystemExit('the program is another one: nothing was rendered')
stack, placed = json.loads(pathlib.Path('G:/strehl-work/tb3-window/stacks.json').read_text('utf-8'))[LABEL]
if not sha(placed).startswith(MAP):
    raise SystemExit('the placement map is another one: nothing was rendered')
render.marks(switches)                                                          # refuses a switch or a value that the program does not know
print('program', IS, '| placement', MAP, '| the cure set', theirs, '| this sets', switches, flush=True)
if '--trial' in sys.argv:
    sys.path.insert(0, str(TREE / 'scripts'))
    import bench
    r = render.fold(str(bench.made_stack().stack), program=PROGRAM, switches=switches, out=G / 'trial')
elif '--dry' in sys.argv:
    print('locks:', os.environ.get('BENCH_LOCKS') or 'BENCH_LOCKS IS NOT SET', '| BENCH_NEED_GB:', os.environ.get('BENCH_NEED_GB') or 'not set, right',
          '| the shots are there:', pathlib.Path(stack).is_dir(), '| it will land under', G / 'whole' / LABEL)
    raise SystemExit
else:
    if not os.environ.get('BENCH_LOCKS') or os.environ.get('BENCH_NEED_GB'):
        raise SystemExit('set BENCH_LOCKS to the lock folder, and leave BENCH_NEED_GB unset: nothing was rendered')
    home = G / 'home' / 'stacks.json'; home.parent.mkdir(parents=True, exist_ok=True)
    home.write_text(json.dumps({'stacks': {LABEL: {'path': stack, 'map': placed}}, 'closed': []}), 'utf-8')      # on this disk only
    r = render.fold(LABEL, program=PROGRAM, switches=switches, out=G / 'whole')
where = pathlib.Path(r['folder']) / 'master.tiff'
print('exit', r['exit'], r['stopped'] or 'not stopped', '| the capture is unchanged:', r['capture_unchanged'], '| master', r['master'], '| in', where if '--trial' not in sys.argv else 'the trial folder')
if r['exit'] or r['stopped'] or not r['master']:
    raise SystemExit('IT FAILED: its folder keeps the log')
