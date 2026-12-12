"""Review of gate-windows' caches: renders killed midway, and two renders of one capture at once in one cache.
Holds the GPU lock (through the queue, as render.py does) for the whole run; every render is the CPU fold
(STREHL_GPU_FOLD=off) so two can run at once; below-normal priority; masters hashed then deleted.

  python plan3.py <exe> <log>
"""
import hashlib
import os
import pathlib
import shutil
import subprocess
import sys
import time

LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
LOCK, QUEUE, QUIET = LOCKS / 'gpu.lock', LOCKS / 'queue', LOCKS / 'quiet.flag'
SCR = pathlib.Path('C:/strehl-scratch/impl/review-gate6')
CAP = 'C:/strehl-scratch/impl/rig/caps/day2/stack-1797014497191-1156'
exe, logp = sys.argv[1], sys.argv[2]
log = open(logp, 'a', encoding='utf-8')


def say(s):
    log.write(s + '\n')
    log.flush()


def env_for(tag, cache, extra):
    out = SCR / 'out' / tag
    out.mkdir(parents=True, exist_ok=True)
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
    env.update({
        'STREHL_UI_PROGRESS': '1', 'STREHL_GPU_FOLD': 'off', 'STREHL_TEMPORAL_ENERGY': 'off',
        'STREHL_DEPTH_MAP': 'on', 'STREHL_HIGHLIGHT_REPORT': str(out / 'highlight-report.jsonl'),
        'STREHL_ALIGN_TILES': 'infocus', 'STREHL_HIGHLIGHT_SHIFT': 'fallback', 'STREHL_TONE_GROUND': 'key',
        'STREHL_GROUND_REGION': 'robust', 'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_PIXEL_SHIFT_ASSEMBLY': 'refused',
        'STREHL_RESTORE_GLINTS': 'carry', 'STREHL_CACHE_DIR': str(SCR / 'caches' / cache),
        'STREHL_PIXEL_SHIFT_OFFSETS': 'windows-first',
    })
    env.update(extra)
    (SCR / 'caches' / cache).mkdir(parents=True, exist_ok=True)
    m = out / 'master.tiff'
    if m.exists():
        m.unlink()
    cmd = [exe, 'stack', CAP, '--merge', 'pyramid', '--srgb', '--out', str(out / 'result.tiff'), '--linear-master', str(m)]
    return cmd, env, out


def start(tag, cache, extra=None):
    cmd, env, out = env_for(tag, cache, extra or {})
    f = open(out / 'log.txt', 'w', encoding='utf-8', errors='replace')
    p = subprocess.Popen(cmd, env=env, stdout=f, stderr=subprocess.STDOUT, creationflags=0x00004000)
    return p, out, f


def finish(tag, p, out, f):
    rc = p.wait()
    f.close()
    m = out / 'master.tiff'
    sha = None
    if m.exists():
        h = hashlib.sha256()
        with open(m, 'rb') as fh:
            for c in iter(lambda: fh.read(1 << 24), b''):
                h.update(c)
        sha = h.hexdigest()
        m.unlink()
    (out / 'result.tiff').unlink(missing_ok=True)
    kept = [l.strip()[:150] for l in open(out / 'log.txt', encoding='utf-8', errors='replace') if 'kept' in l or 'journal' in l.lower()]
    say('%s exit %s master %s | %s' % (tag, rc, sha, ' || '.join(kept[:4])))


def kill_after(tag, cache, secs):
    p, out, f = start(tag, cache)
    time.sleep(secs)
    p.kill()
    p.wait()
    f.close()
    say('%s killed after %d s' % (tag, secs))


while QUIET.exists() or 'wow.exe' in subprocess.run(['tasklist'], capture_output=True, text=True).stdout.lower():
    time.sleep(30)
QUEUE.mkdir(parents=True, exist_ok=True)
ticket = QUEUE / (time.strftime('%Y%m%d%H%M%S') + '-review-gate6.txt')
ticket.write_text('review-gate6 plan3\n')
held = False
try:
    while True:
        older = any(t.name < ticket.name and time.time() - t.stat().st_mtime < 1200 for t in QUEUE.iterdir())
        if not older:
            try:
                LOCK.mkdir()
                held = True
                break
            except FileExistsError:
                pass
        time.sleep(15)
    (LOCK / 'owner.txt').write_text('review-gate6 plan3 %s\n' % time.strftime('%Y-%m-%d %H:%M:%S'))
    ticket.unlink(missing_ok=True)
    finish('cpu-cold', *start('cpu-cold', 'k0'))
    # killed midway: early (group checks, windows journal), later (fold, plan kept at its end), then warm
    for secs in (8, 25, 45):
        kill_after('kill-%d' % secs, 'k1', secs)
    finish('kill-warm', *start('kill-warm', 'k1'))
    finish('kill-warm2', *start('kill-warm2', 'k1'))
    # two at once in one fresh cache, then a warm render from it
    a = start('conc-a', 'k2')
    time.sleep(1)
    b = start('conc-b', 'k2')
    finish('conc-a', *a)
    finish('conc-b', *b)
    finish('conc-warm', *start('conc-warm', 'k2'))
    # two at once, both warm-ish: one cache already holding the journal, refinement and plan
    a = start('conc2-a', 'k2')
    b = start('conc2-b', 'k2')
    finish('conc2-a', *a)
    finish('conc2-b', *b)
finally:
    ticket.unlink(missing_ok=True)
    if held:
        (LOCK / 'owner.txt').unlink(missing_ok=True)
        LOCK.rmdir()
