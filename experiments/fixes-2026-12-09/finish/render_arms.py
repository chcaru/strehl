r"""Engine photographs, ground region off vs robust (fix-finish-2026-12-09).

python render_arms.py <cli.exe> <outroot> <name>... ; names: bfly scarab wclose wlife s650
(FINISH_ARMS=off,robust and FINISH_SUFFIX= choose the arms and an output suffix.)
Environment as the desktop renders (experiments/round-2026-12-08/plan/prof.py env_for, without
the trace/perf outputs). Each render holds C:\strehl-scratch\sw\locks\render.lock (created
exclusively; polled every 30 s when taken). One cache per capture, shared by both arms (the key
is a post-step of the photograph; same build). The capture directory listing (name, size, mtime)
is recorded before and after every render.
"""
import os, sys, json, time, subprocess, pathlib, hashlib
CAPTURES = {'bfly': 'D:/StrehlCaptures/stack-1796648455445-2293', 'scarab': 'D:/StrehlCaptures/stack-1796268703331-23913',
            'wclose': 'D:/StrehlCaptures/stack-1795476520452-8651', 'wlife': 'D:/StrehlCaptures/stack-1795460665629-8651',
            's650': 'D:/StrehlCaptures/stack-1796516720085-650'}
LOCK = pathlib.Path('C:/strehl-scratch/sw/locks/render.lock')
cli, root = sys.argv[1], pathlib.Path(sys.argv[2])
ARMS = os.environ.get('FINISH_ARMS', 'off,robust').split(',')
SUFFIX = os.environ.get('FINISH_SUFFIX', '')
def listing(d):
    h = hashlib.sha256()
    for p in sorted(pathlib.Path(d).rglob('*')):
        st = p.stat(); h.update(f'{p.relative_to(d)}|{st.st_size}|{st.st_mtime_ns}\n'.encode())
    return h.hexdigest()
def take_lock(tag):
    while True:
        try:
            fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, f'finish {tag} {time.strftime("%H:%M:%S")}\n'.encode()); os.close(fd); return
        except FileExistsError:
            time.sleep(30)
for name in sys.argv[3:]:
    cap = CAPTURES[name]
    for arm in ARMS:
        out = root / f'{name}-{arm}{SUFFIX}'; out.mkdir(parents=True, exist_ok=True)
        if (out / 'result.tiff').exists():
            continue
        env = {k: v for k, v in os.environ.items() if not k.upper().startswith('STREHL_') and not k.upper().startswith('RAYON_')}
        env.update({'STREHL_UI_PROGRESS': '1', 'STREHL_GPU_FOLD': 'auto', 'STREHL_TEMPORAL_ENERGY': 'off',
                    'STREHL_TIFF_COMPRESS': 'deflate', 'STREHL_DEPTH_MAP': 'on', 'STREHL_ALIGN_TILES': 'infocus',
                    'STREHL_HIGHLIGHT_SHIFT': 'fallback', 'STREHL_TONE_GROUND': 'key', 'STREHL_PIXEL_SHIFT': 'remosaic',
                    'STREHL_PIXEL_SHIFT_ASSEMBLY': 'refused', 'STREHL_RESTORE_GLINTS': 'carry',
                    'STREHL_HIGHLIGHT_REPORT': str(out / 'highlight-report.jsonl'),
                    'STREHL_CACHE_DIR': str(root / 'cache' / name), 'STREHL_GROUND_REGION': arm})
        before = listing(cap)
        take_lock(f'{name}-{arm}')
        t0 = time.time()
        try:
            with open(out / 'render.log', 'w', encoding='utf-8', errors='replace') as log:
                p = subprocess.run([cli, 'stack', cap, '--merge', 'pyramid', '--srgb', '--out', str(out / 'result.tiff'),
                                    '--linear-master', str(out / 'master.tiff')], env=env, stdout=log, stderr=subprocess.STDOUT)
        finally:
            LOCK.unlink()
        rec = {'name': name, 'arm': arm + SUFFIX, 'cli': cli, 'capture': cap, 'rc': p.returncode, 'wall_s': round(time.time() - t0, 1),
               'capture_unchanged': listing(cap) == before}
        keyline = [l.strip() for l in open(out / 'render.log', encoding='utf-8', errors='replace') if 'tone ground key' in l]
        rec['key'] = keyline[-1] if keyline else None
        print(json.dumps(rec), flush=True)
        with open(root / 'renders.jsonl', 'a') as f:
            f.write(json.dumps(rec) + '\n')
