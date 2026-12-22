"""qf-closeupfinish: a scratch desktop driven by its control interface, under the shared lock.

Program: candidate 23's package. Headless, scratch catalog, presets, preferences, cache and LOCALAPPDATA.
Never the installed Strehl, never the owner's catalog. After qf-restack's drive.py; the idle wait is dropped (the
round's rule of 15:20 on 2026-12-21), the rest of the lock, ticket and memory rules are kept.

    with desk.Lock('tag'): ...            ticket, oldest first, gpu.lock, 27 GB (or need_gb) available
    d = desk.Desk('session-name'); d.launch(...); d.call({...}); d.snap(); d.shutdown()
"""
import hashlib
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import time

import psutil

W = pathlib.Path(r'C:\strehl-scratch\impl\qf-closeupfinish')
PKG = pathlib.Path(r'C:\strehl-scratch\impl\integration\c23\package')
EXE, CLI = PKG / 'Strehl.exe', PKG / 'strehl-cli.exe'
CTL = r'C:\strehl-scratch\impl\wt\qf-closeupfinish\scripts\strehl-control.py'
STATE, LOCAL = W / 'state', W / 'local'
LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
LOCK, QUEUE, QUIET = LOCKS / 'gpu.lock', LOCKS / 'queue', LOCKS / 'quiet.flag'
LEDGER = W / 'ledger.txt'
MEMSW = {'STREHL_DECODE_THREADS': '4', 'STREHL_READ_AHEAD_MB': '2048', 'STREHL_PYRAMID_WORKERS': '2'}


def note(line):
    with open(LEDGER, 'a', encoding='utf-8') as f:
        f.write('%s %s\n' % (time.strftime('%Y-%m-%d %H:%M:%S'), line))
    print(time.strftime('%H:%M:%S'), line, flush=True)


def free_gb():
    return psutil.virtual_memory().available / 2 ** 30


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for c in iter(lambda: f.read(1 << 24), b''):
            h.update(c)
    return h.hexdigest()


def env():
    e = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
    e.update(MEMSW)
    e['LOCALAPPDATA'] = str(LOCAL)
    return e


class Lock:
    def __init__(self, tag, need_gb=27.0):
        self.tag, self.need = tag, need_gb

    def __enter__(self):
        self.ticket = QUEUE / ('%s-qf-closeupfinish.txt' % time.strftime('%Y%m%dT%H%M%SZ', time.gmtime()))
        self.ticket.write_text('qf-closeupfinish %s\n' % self.tag)
        n = 0
        try:
            while True:
                names = sorted(t.name for t in QUEUE.iterdir())
                if names[0] == self.ticket.name and not QUIET.exists() and not LOCK.exists() and free_gb() >= self.need:
                    try:
                        LOCK.mkdir()
                        break
                    except FileExistsError:
                        pass
                if n % 30 == 0:
                    note('%s waits: oldest %s lock %s quiet %s available %.1f GB' % (
                        self.tag, names[0], LOCK.exists(), QUIET.exists(), free_gb()))
                n += 1
                time.sleep(10)
        except BaseException:
            self.ticket.unlink(missing_ok=True)
            raise
        (LOCK / 'owner.txt').write_text('qf-closeupfinish %s %s\n' % (self.tag, time.strftime('%Y-%m-%d %H:%M:%S')))
        note('%s lock taken, available %.1f GB' % (self.tag, free_gb()))
        return self

    def __exit__(self, *a):
        (LOCK / 'owner.txt').unlink(missing_ok=True)
        try:
            LOCK.rmdir()
        except OSError as e:
            note('lock not removed: %s' % e)
        self.ticket.unlink(missing_ok=True)
        note('%s lock released' % self.tag)


class Desk:
    def __init__(self, name):
        self.session = STATE / name / 'ready.json'

    def ctl(self, *a, timeout=280):
        r = subprocess.run([sys.executable, '-I', CTL, '--exe', str(EXE), '--session-file', str(self.session),
                            '--timeout', '240', *a], capture_output=True, text=True, encoding='utf-8', env=env(),
                           timeout=timeout)
        return r.returncode, r.stdout, r.stderr

    def launch(self, *a, catalog=None):
        self.session.parent.mkdir(parents=True, exist_ok=True)
        LOCAL.mkdir(parents=True, exist_ok=True)
        rc, out, err = self.ctl('launch', '--catalog', str(catalog or STATE / 'catalog.json'), '--capture-settings',
                                str(STATE / 'capture-scratch.json'), '--output-dir', str(W / 'library'), *a)
        note('launch exit %d %s %s' % (rc, out.strip()[:300], err.strip()[:300]))
        if rc:
            raise SystemExit('launch failed')
        self.pid = json.loads(self.session.read_text())['pid']

    def snap(self):
        rc, out, err = self.ctl('snapshot')
        if rc:
            raise RuntimeError('snapshot failed: %s %s' % (out[:300], err[:300]))
        d = json.loads(out)['data']
        return d['revision'], d['result']

    def call(self, command, quiet=False):
        rev, _ = self.snap()
        with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False, encoding='utf-8', dir=W / 'work') as f:
            json.dump({'expected_revision': rev, 'command': command}, f)
        rc, out, err = self.ctl('call', '--request', f.name)
        os.unlink(f.name)
        if not quiet:
            note('call %s -> exit %d %s %s' % (json.dumps(command)[:300], rc, out.strip()[:300], err.strip()[:200]))
        return rc, (json.loads(out) if out.strip() else None)

    def wait(self, done, what, limit=1200, stop_gb=10.0):
        t0, low = time.time(), 1e9
        while time.time() - t0 < limit:
            low = min(low, free_gb())
            if low < stop_gb:
                note('%s STOPPING: available %.1f GB' % (what, low))
                self.call({'operation': 'cancel_stack'})
                raise SystemExit('memory')
            try:
                _, s = self.snap()
                if done(s):
                    note('%s done in %.0f s, lowest available %.1f GB' % (what, time.time() - t0, low))
                    return s
            except RuntimeError as e:
                note('%s snapshot: %s' % (what, e))
            time.sleep(2)
        raise SystemExit('%s: time limit' % what)

    def shutdown(self):
        for _ in range(30):
            rc, out, err = self.ctl('shutdown')
            if rc == 0:
                break
            time.sleep(3)
        note('shutdown exit %d %s %s' % (rc, out.strip()[:200], err.strip()[:200]))
        for _ in range(60):
            if not psutil.pid_exists(self.pid):
                note('desktop %d exited' % self.pid)
                return True
            time.sleep(1)
        note('desktop %d STILL RUNS' % self.pid)
        return False


def slim(x, n=300):
    if isinstance(x, str):
        return x if len(x) <= n else x[:40] + '...(%d)' % len(x)
    if isinstance(x, dict):
        return {k: slim(v, n) for k, v in x.items()}
    if isinstance(x, list):
        return [slim(v, n) for v in x]
    return x
