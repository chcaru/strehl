r"""Root copy of finish/quiet_slot.py (2026-12-09 04:45): the smoothness A/B is on STREHL_GROUND_REGION
(off vs robust; the dither is not flipped). Timings under host-quiet.lock (fix-finish-2026-12-09): rule 51 for the ground region and the
desktop smoothness A/B for the dither.

python quiet_slot.py <cli.exe> <ui.exe> <outroot>
Waits until host-quiet.lock, render.lock and rig.lock are absent, no cargo/rustc/strehl process
runs except the owner's Strehl.exe (left alone) and Wow.exe has been gone 5 minutes; then creates
host-quiet.lock (exclusive) and holds it at most 30 minutes.
1. Engine: s650 (the key acts on 61 % of the frame), STREHL_GROUND_REGION off vs robust,
   GPU fold (auto) and CPU fold (STREHL_GPU_FOLD=off), STREHL_FOLD_TRACE=1, interleaved, 3 each,
   one warm-up render first (cache filled; not counted). Environment as render_arms.py.
2. Desktop: scripts/check-smoothness.py develop route on the saved s650 render, drag-script.json,
   STREHL_DITHER off vs tpdf interleaved, 3 each.
Host load (tasklist of heavy processes, free memory) recorded before each run.
"""
import os, sys, json, time, subprocess, pathlib
LOCKS = pathlib.Path('C:/strehl-scratch/sw/locks')
cli, ui, root = sys.argv[1], sys.argv[2], pathlib.Path(sys.argv[3]); root.mkdir(parents=True, exist_ok=True)
HERE = pathlib.Path(__file__).resolve().parent
WT = HERE.parents[2]
CAP = 'D:/StrehlCaptures/stack-1796516720085-650'
RUN = 'C:/Users/chris/Pictures/Strehl/strehl-1796517716087-30520-0'
def procs():
    out = subprocess.run(['tasklist', '/fo', 'csv', '/nh'], capture_output=True, text=True).stdout
    rows = [l.strip('"').split('","') for l in out.splitlines() if l]
    return [(r[0], r[1], r[4]) for r in rows if len(r) > 4]
def foreign(ps):
    bad = []
    for name, pid, mem in ps:
        n = name.lower()
        if n in ('cargo.exe', 'rustc.exe') or (n.startswith('strehl') and name != 'Strehl.exe') or n == 'wow.exe':
            bad.append(f'{name}:{pid}')
    return bad
def host():
    ps = procs()
    heavy = sorted(ps, key=lambda r: -int(r[2].replace(',', '').split()[0]))[:6]
    import ctypes
    class MS(ctypes.Structure):
        _fields_ = [('len', ctypes.c_ulong), ('load', ctypes.c_ulong), ('total', ctypes.c_ulonglong), ('avail', ctypes.c_ulonglong),
                    ('tp', ctypes.c_ulonglong), ('ap', ctypes.c_ulonglong), ('tv', ctypes.c_ulonglong), ('av', ctypes.c_ulonglong), ('ae', ctypes.c_ulonglong)]
    m = MS(); m.len = ctypes.sizeof(MS); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return {'heavy': [f'{n}:{m}' for n, _, m in heavy], 'free_gb': round(m.avail / 2**30, 1), 'mem_load_pct': m.load}
wow_seen = time.time()
while True:
    ps = procs(); bad = foreign(ps)
    if any(n.lower() == 'wow.exe' for n, _, _ in ps): wow_seen = time.time()
    locks = [p.name for p in LOCKS.glob('*.lock')]
    slot = LOCKS / 'next-slot.txt'
    queued = slot.exists() and not slot.read_text().strip().lower().startswith('finish')
    if not bad and not locks and not queued and time.time() - wow_seen > 300:
        try:
            fd = os.open(LOCKS / 'host-quiet.lock', os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, f'root finish timings {time.strftime("%H:%M:%S")} (max 30 min)\n'.encode()); os.close(fd); break
        except FileExistsError:
            pass
    print(time.strftime('%H:%M:%S'), 'waiting', bad, locks, 'queued' if queued else '', flush=True); time.sleep(45)
t_start = time.time(); log = open(root / 'quiet.jsonl', 'a')
host()  # fail here, not after the lock is useful
# A render that started in the same instant finishes first (the holder implicitly holds render.lock).
while (LOCKS / 'render.lock').exists() or foreign(procs()):
    if time.time() - t_start > 300:
        (LOCKS / 'host-quiet.lock').unlink(missing_ok=True); print('gave up: lanes still busy', flush=True); raise SystemExit(3)
    time.sleep(10)
def rec(d):
    d['t'] = time.strftime('%H:%M:%S'); print(json.dumps(d), flush=True); log.write(json.dumps(d) + '\n'); log.flush()
try:
    def render(tag, arm, fold):
        out = root / tag; out.mkdir(parents=True, exist_ok=True)
        env = {k: v for k, v in os.environ.items() if not k.upper().startswith('STREHL_') and not k.upper().startswith('RAYON_')}
        env.update({'STREHL_UI_PROGRESS': '1', 'STREHL_GPU_FOLD': fold, 'STREHL_TEMPORAL_ENERGY': 'off',
                    'STREHL_TIFF_COMPRESS': 'deflate', 'STREHL_DEPTH_MAP': 'on', 'STREHL_ALIGN_TILES': 'infocus',
                    'STREHL_HIGHLIGHT_SHIFT': 'fallback', 'STREHL_TONE_GROUND': 'key', 'STREHL_PIXEL_SHIFT': 'remosaic',
                    'STREHL_PIXEL_SHIFT_ASSEMBLY': 'refused', 'STREHL_RESTORE_GLINTS': 'carry', 'STREHL_FOLD_TRACE': '1',
                    'STREHL_CACHE_DIR': str(root / 'cache'), 'STREHL_GROUND_REGION': arm})
        h = host(); t0 = time.time()
        with open(out / 'render.log', 'w', encoding='utf-8', errors='replace') as lg:
            p = subprocess.run([cli, 'stack', CAP, '--merge', 'pyramid', '--srgb', '--out', str(out / 'result.tiff'),
                                '--linear-master', str(out / 'master.tiff')], env=env, stdout=lg, stderr=subprocess.STDOUT)
        rec({'kind': 'render', 'tag': tag, 'arm': arm, 'fold': fold, 'rc': p.returncode, 'wall_s': round(time.time() - t0, 2), 'host': h})
    render('warm', 'off', 'auto')
    for i in range(3):
        for fold in ('auto', 'off'):
            for arm in (('off', 'robust') if i % 2 == 0 else ('robust', 'off')):
                render(f'{fold}-{arm}-{i}', arm, fold)
    for i in range(3):
        for arm in (('off', 'robust') if i % 2 == 0 else ('robust', 'off')):
            if time.time() - t_start > 28 * 60: rec({'kind': 'stop', 'why': '30 min'}); raise SystemExit
            h = host(); out = root / f'smooth-{arm}-{i}'
            p = subprocess.run([sys.executable, str(WT / 'scripts/check-smoothness.py'), 'run', '--exe', ui, '--run', RUN,
                                '--catalog', 'C:/Users/chris/AppData/Local/strehl/projects.json', '--route', 'develop',
                                '--script', str(HERE.parent / 'finish' / 'drag-script.json'), '--env', f'STREHL_GROUND_REGION={arm}', '--out', str(out)],
                               capture_output=True, text=True)
            (root / f'smooth-{arm}-{i}.log').write_text(p.stdout + p.stderr)
            rec({'kind': 'smooth', 'arm': arm, 'i': i, 'rc': p.returncode, 'host': h})
finally:
    (LOCKS / 'host-quiet.lock').unlink(missing_ok=True)
    rec({'kind': 'released', 'held_s': round(time.time() - t_start)})
