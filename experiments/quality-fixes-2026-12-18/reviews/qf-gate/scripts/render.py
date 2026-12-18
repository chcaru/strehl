"""Reviewer qf-review-gate (adapted from lane qf-gate's render.py): a batch of isolated strehl renders under the round's render rule (quality fixes 2026-12-18).

    python -I render.py <batch file>

The batch file holds one render a line: `<tag> <exe> <capture dir> [KEY=VALUE ...]`; `#` starts a comment.
Adapted from lane qh-shadow's render.py (itself qh-compute's and c4-pair's).

Environment of each render: the desktop's for a four-shot capture (candidate 19's `jobs.rs` `render_command`,
every setting at its default; TIFF compression not set, which leaves pixels unchanged), every STREHL_* and RAYON_*
of the caller removed, then: STREHL_CACHE_DIR an empty private cache in the render's folder (never the capture's,
never the owner's); LOCALAPPDATA a scratch folder of this lane; the round's memory switches
STREHL_DECODE_THREADS=4, STREHL_READ_AHEAD_MB=2048, STREHL_PYRAMID_WORKERS=2; STREHL_GPU_FOLD=auto unless the
line sets STREHL_GPU_FOLD=off. Every other KEY=VALUE is set as given (STREHL_GROUP_CHECK_GAIN=on and
STREHL_GROUP_CHECK_VERIFY=1 for the gain arm).

The round's rule: a ticket `<UTC time>-qf-review-gate.txt` in locks/queue; wait until it is the oldest, then mkdir
gpu.lock with owner.txt; both removed when the batch ends, also when it fails. Each render starts only with
33 GB available, idle_s >= 300 and wow=0 (the root's idle probe) and no quiet.flag; a watchdog stops it (by its
own pid) under 10 GB available, or if the owner comes back (idle_s under 60), and the batch then ends. The input
folder's listing is compared before and after. Wall times are not recorded (no lane measures speed).
Outputs: C:/strehl-scratch/impl/qf-review-gate/render/<tag>/ (master.tiff, log.txt, the per-group record, sha256.txt);
the sRGB result.tiff is deleted after.
"""
import hashlib
import os
import pathlib
import re
import shutil
import subprocess
import sys
import time

import psutil

LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
LOCK = LOCKS / 'gpu.lock'
QUEUE = LOCKS / 'queue'
QUIET = LOCKS / 'quiet.flag'
SCR = pathlib.Path('C:/strehl-scratch/impl/qf-review-gate/render')
LOCAL = pathlib.Path('C:/strehl-scratch/impl/qf-review-gate/local')
MIN_FREE = 33.0
KILL_UNDER = 10.0
MEMSW = {'STREHL_DECODE_THREADS': '4', 'STREHL_READ_AHEAD_MB': '2048', 'STREHL_PYRAMID_WORKERS': '2'}


def free_gb():
    return psutil.virtual_memory().available / 2 ** 30


def idle():
    r = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
                        r'C:\strehl-scratch\impl\root\idle.ps1'], capture_output=True, text=True)
    m = re.search(r'idle_s=([\d,]+)', r.stdout)
    w = re.search(r'wow=(\d+)', r.stdout)
    return (int(m.group(1).replace(',', '')) if m else 0), (int(w.group(1)) if w else 1)


def ready():
    i, w = idle()
    return i >= 300 and w == 0 and free_gb() >= MIN_FREE and not QUIET.exists(), i, w


def listing(d):
    return [(str(p.relative_to(d)), p.stat().st_size, p.stat().st_mtime_ns) for p in sorted(pathlib.Path(d).rglob('*'))]


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 24), b''):
            h.update(chunk)
    return h.hexdigest()


def note(line):
    SCR.mkdir(parents=True, exist_ok=True)
    with open(SCR / 'renders.txt', 'a', encoding='utf-8') as f:
        f.write('%s %s\n' % (time.strftime('%Y-%m-%d %H:%M:%S'), line))
    print(line, flush=True)


def render(tag, exe, capture, kv):
    out = SCR / tag
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    # CACHE=<dir>: a shared cache kept between renders (the journal test); else a private one, deleted after.
    shared = kv.pop('CACHE', None)
    cache = pathlib.Path(shared) if shared else out / 'cache'
    cache.mkdir(parents=True, exist_ok=True)
    LOCAL.mkdir(parents=True, exist_ok=True)
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
    env.update({
        'STREHL_UI_PROGRESS': '1', 'STREHL_GPU_FOLD': 'auto', 'STREHL_TEMPORAL_ENERGY': 'off',
        'STREHL_DEPTH_MAP': 'on', 'STREHL_HIGHLIGHT_REPORT': str(out / 'highlight-report.jsonl'),
        'STREHL_ALIGN_TILES': 'infocus', 'STREHL_HIGHLIGHT_SHIFT': 'fallback', 'STREHL_TONE_GROUND': 'key',
        'STREHL_GROUND_REGION': 'robust', 'STREHL_CACHE_DIR': str(cache), 'LOCALAPPDATA': str(LOCAL),
        'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_PIXEL_SHIFT_ASSEMBLY': 'refused',
        'STREHL_RESTORE_GLINTS': 'carry',
    })
    env.update(MEMSW)
    env.update(kv)
    master = out / 'master.tiff'
    cmd = [exe, 'stack', capture, '--merge', 'pyramid', '--srgb', '--out', str(out / 'result.tiff'),
           '--linear-master', str(master)]
    before = listing(capture)
    lowest, stopped, owner = None, False, False
    last = 0.0
    with open(out / 'log.txt', 'w', encoding='utf-8', errors='replace') as log:
        log.write('tag %s exe %s capture %s set %s available_gb %.1f start %s\n' % (
            tag, exe, capture, ' '.join('%s=%s' % x for x in sorted(kv.items())), free_gb(),
            time.strftime('%Y-%m-%d %H:%M:%S')))
        log.flush()
        p = subprocess.Popen(cmd, env=env, stdout=log, stderr=subprocess.STDOUT, creationflags=0x00004000)
        log.write('pid %d\n' % p.pid)
        log.flush()
        while p.poll() is None:
            fg = free_gb()
            lowest = fg if lowest is None else min(lowest, fg)
            if fg < KILL_UNDER:
                stopped = True
                p.kill()
                log.write('\nSTOPPED by the watchdog: available %.1f GB\n' % fg)
                break
            if time.time() - last > 10:
                last = time.time()
                i, _ = idle()
                if i < 60:
                    stopped = owner = True
                    p.kill()
                    log.write('\nSTOPPED: owner back (idle_s %d)\n' % i)
                    break
            time.sleep(2)
        p.wait()
        log.write('\nexit %d\n' % p.returncode)
    same = before == listing(capture)
    digest = sha(master) if master.exists() and not stopped else None
    (out / 'sha256.txt').write_text('%s\nexit %d\ninput-unchanged %s\nlowest-available-gb %s\n' % (
        digest, p.returncode, same, None if lowest is None else round(lowest, 1)))
    note('%s exit %d master %s input-unchanged %s lowest-available-gb %s%s' % (
        tag, p.returncode, digest, same, None if lowest is None else round(lowest, 1), ' STOPPED' if stopped else ''))
    if not shared:
        shutil.rmtree(cache, ignore_errors=True)
    (out / 'result.tiff').unlink(missing_ok=True)
    return not stopped and p.returncode == 0, owner


def main(batch):
    jobs = []
    for line in open(batch, encoding='utf-8'):
        line = line.split('#', 1)[0].strip()
        if line:
            t = line.split()
            jobs.append((t[0], t[1], t[2], dict(x.split('=', 1) for x in t[3:])))
    ticket = QUEUE / ('%s-qf-review-gate.txt' % time.strftime('%Y%m%dT%H%M%SZ', time.gmtime()))
    ticket.write_text('qf-review-gate renders: %s\n' % ', '.join(j[0] for j in jobs))
    held = False
    try:
        while True:
            oldest = sorted(t.name for t in QUEUE.glob('*.txt'))[0]
            if oldest == ticket.name and not QUIET.exists():
                try:
                    LOCK.mkdir()
                    held = True
                    break
                except FileExistsError:
                    pass
            time.sleep(30)
        (LOCK / 'owner.txt').write_text('qf-review-gate renders %s\n' % time.strftime('%Y-%m-%d %H:%M:%S'))
        note('lock taken for %d renders' % len(jobs))
        for tag, exe, capture, kv in jobs:
            waited = 0
            while True:
                ok, i, w = ready()
                if ok:
                    break
                if waited % 600 == 0:
                    note('%s waiting: idle_s %d wow %d available %.1f GB' % (tag, i, w, free_gb()))
                time.sleep(30)
                waited += 30
            done, owner = render(tag, exe, capture, kv)
            if owner or not done:
                note('batch ended after %s (owner back or a failure)' % tag)
                break
    finally:
        if held:
            (LOCK / 'owner.txt').unlink(missing_ok=True)
            LOCK.rmdir()
        ticket.unlink(missing_ok=True)
        note('lock and ticket released')


if __name__ == '__main__':
    main(sys.argv[1])
