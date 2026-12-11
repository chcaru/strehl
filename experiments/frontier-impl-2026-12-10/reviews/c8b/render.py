"""c8b review q6: render one kept stack with p4b's release build to get its per-group record (v2).
python -I render.py <tag> <exe> <capture>  -- outputs in q6/out/<tag>, cache and warp map in q6/cache.
Takes the GPU lock through the queue (ticket oldest first), releases it at the end, also on failure."""
import os, pathlib, subprocess, sys, time
LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks'); LOCK = LOCKS / 'gpu.lock'; QUEUE = LOCKS / 'queue'
SCR = pathlib.Path('C:/strehl-scratch/impl/c8b-review/q6')
tag, exe, capture = sys.argv[1:4]
out = SCR / 'out' / tag; out.mkdir(parents=True, exist_ok=True)
cache = SCR / 'cache' / tag; cache.mkdir(parents=True, exist_ok=True)
env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
env.update({'STREHL_UI_PROGRESS': '1', 'STREHL_GPU_FOLD': 'auto', 'STREHL_TEMPORAL_ENERGY': 'off',
    'STREHL_DEPTH_MAP': 'on', 'STREHL_HIGHLIGHT_REPORT': str(out / 'highlight-report.jsonl'),
    'STREHL_ALIGN_TILES': 'infocus', 'STREHL_HIGHLIGHT_SHIFT': 'fallback', 'STREHL_TONE_GROUND': 'key',
    'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_PIXEL_SHIFT_ASSEMBLY': 'refused', 'STREHL_RESTORE_GLINTS': 'carry',
    'STREHL_CACHE_DIR': str(cache)})
cmd = [exe, 'stack', capture, '--merge', 'pyramid', '--srgb', '--out', str(out / 'result.tiff')]
QUEUE.mkdir(parents=True, exist_ok=True)
ticket = QUEUE / (time.strftime('%Y%m%d%H%M%S') + '-c8b-review.txt'); ticket.write_text('c8b-review %s\n' % tag)
def older():
    now = time.time()
    return any(t.name < ticket.name and now - t.stat().st_mtime < 20 * 60 for t in QUEUE.iterdir())
held = False; rc = None
try:
    while True:
        if not older():
            try:
                LOCK.mkdir(); held = True; break
            except FileExistsError:
                pass
        time.sleep(15)
    (LOCK / 'owner.txt').write_text('c8b-review %s %s\n' % (tag, time.strftime('%Y-%m-%d %H:%M:%S')))
    ticket.unlink(missing_ok=True)
    with open(out / 'log.txt', 'w', encoding='utf-8', errors='replace') as log:
        log.write('capture %s exe %s\n' % (capture, exe)); log.flush()
        rc = subprocess.Popen(cmd, env=env, stdout=log, stderr=subprocess.STDOUT, creationflags=0x00004000).wait()
        log.write('\nexit %d\n' % rc)
finally:
    ticket.unlink(missing_ok=True)
    if held:
        (LOCK / 'owner.txt').unlink(missing_ok=True); LOCK.rmdir()
print(tag, 'exit', rc, flush=True)
sys.exit(rc if rc is not None else 1)
