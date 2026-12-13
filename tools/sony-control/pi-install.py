#!/usr/bin/env python3
"""Install, update or roll back the Strehl Capture host on the machine it runs on.

deploy-pi.py sends this file over SSH (as root, or as the service's user for a dry run) with its
plan in SPEC_JSON. It can also be run directly with a plan file, which is how a placement test
into an alternate root works: `python3 pi-install.py plan.json` with `"root": "/some/folder"`.

Install: refuses unless the host is idle; keeps the previous binaries and units in a backup
folder before changing anything; replaces only what differs (the two binaries, the hold
watchdog's service and timer), checks the units with `systemd-analyze verify` before placing
them, creates the hold programs' folder, enables the timer, restarts the host only when a binary
changed, and puts everything back if a step fails. Running it again with the same inputs does
nothing. Rollback: puts back what a backup folder holds and undoes what that deploy added.

One deploy or rollback runs at a time (an flock on headless.json). If the SSH session ends
mid-run, the run goes on to its end, or puts back what was there; from its first change on,
its lines are also kept in /root/strehl-deploy-<time>.log.

Every action is printed as `ACTION ...` (`would ...` in a dry run, which changes nothing); the
last line is `RESULT {json}`. Never prints the pairing key.
"""
import fcntl
import hashlib
import json
import os
import pathlib
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import urllib.request

SPEC_JSON = None  # deploy-pi.py puts the plan here

P = pathlib.Path
NAMES = ('strehl-capture-headless', 'strehl-sony-ptp')
SERVICE = 'strehl-capture.service'
TIMER = 'strehl-hold-watchdog.timer'
WATCHDOG_SERVICE = 'strehl-hold-watchdog.service'
PACKAGE = '/opt/strehl-capture'
CONFIG = '/etc/strehl-capture/headless.json'
UNIT_DIR = '/etc/systemd/system'
# HOLD_PROGRAMS_DIR in strehl-capture's hold.rs; created root-owned, 0755.
HOLD_PROGRAMS = '/usr/local/lib/strehl-capture/holds'
BACKUP_PREFIX = 'strehl-before-deploy-'
# One deploy or rollback at a time (review of lane linux): an flock on this file.
LOCK = CONFIG


class Refused(Exception):
    pass


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


# Review of lane linux: the SSH session may end mid-run (a dropped link, the local
# timeout). The run then goes on to its end, or puts back what was there, instead of
# dying between two steps (after the host's stop, say); its lines go to its log too.
_LOG = []
_LINES = []


def say(line):
    _LINES.append(line)
    for f in _LOG:
        try:
            f.write(line + '\n')
            f.flush()
        except OSError:
            pass
    try:
        print(line, flush=True)
    except (OSError, ValueError):
        # Nobody reads any more: the rest goes to the log only (and the
        # exit code stays the run's).
        sys.stdout = open(os.devnull, 'w')


def keep_going_when_hung_up():
    signal.signal(signal.SIGHUP, signal.SIG_IGN)


def start_log(log_path):
    """From the first change on, every line also goes to `log_path` (a run that
    changes nothing leaves no file)."""
    if _LOG:
        return
    try:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        f = open(log_path, 'a')
        f.write(''.join(line + '\n' for line in _LINES))
        f.flush()
        _LOG.append(f)
    except OSError:
        pass


class Host:
    def __init__(self, spec):
        self.spec = spec
        self.root = P(spec.get('root') or '/')
        self.dry = bool(spec['dry'])
        # Services, the API and systemctl exist only on the live system.
        self.live = self.root == P('/')
        self.actions = []

    def at(self, path):
        return self.root / str(path).lstrip('/')

    def act(self, text, fn=None):
        self.actions.append(text)
        say('ACTION ' + ('would ' if self.dry else '') + text)
        if not self.dry and fn is not None:
            fn()

    def attempt(self, text, fn, failures):
        """`act`, a failure recorded instead of raised: putting back goes on."""
        try:
            self.act(text, fn)
        except Exception as e:
            failures.append(f'{text}: {type(e).__name__}: {e}')
            say(f'ACTION failed: {text}: {e}')

    def run(self, *argv, check=True):
        r = subprocess.run(list(argv), capture_output=True, text=True)
        if check and r.returncode:
            raise RuntimeError(f'{" ".join(argv)}: exit {r.returncode}: {(r.stderr or r.stdout).strip()[-800:]}')
        return r

    # -- reading the host -------------------------------------------------
    def config(self):
        return json.loads(self.at(CONFIG).read_bytes())

    def api_state(self, cfg):
        port = str(cfg.get('bind') or '0.0.0.0:8787').rsplit(':', 1)[1]
        req = urllib.request.Request(f'http://127.0.0.1:{port}/api/state',
                                     headers={'Authorization': 'Bearer ' + cfg['pairing_key']})
        with urllib.request.urlopen(req, timeout=3) as r:
            return json.load(r)

    def idle(self, cfg):
        """Refuses while anything could be lost by a restart."""
        ram = self.at(cfg['transfer']['ram_directory'])
        queue = self.at(cfg['transfer']['state_directory'])
        if ram.is_dir() and any(ram.iterdir()):
            raise Refused('RAWs are waiting in the RAM folder')
        if (queue / 'pending-transfer.json').exists() or any((queue / 'pending-transfers').glob('*')):
            raise Refused('RAWs are waiting to be sent')
        if self.live and self.service_active(SERVICE):
            s = self.api_state(cfg)
            if s.get('busy') or s.get('phase') in ('capturing', 'paused', 'scanning'):
                raise Refused(f'the host is busy ({s.get("phase")})')
            if s.get('connected'):
                raise Refused('the camera is connected: disconnect it first')
            if ((s.get('schedule') or {}).get('job') or {}).get('stage') in ('armed', 'running'):
                raise Refused('a stack is scheduled')
            if (s.get('storage') or {}).get('pending_frames'):
                raise Refused('RAWs are pending')
            # Review of lane linux: a hold applied outside a capture (standing,
            # or a test) would be released only by the next start's sweep.
            on = holds_on(s)
            if on:
                raise Refused(f'holds are applied ({", ".join(map(str, on))}): release them first')

    def service_active(self, unit):
        return self.live and self.run('systemctl', 'is-active', unit, check=False).stdout.strip() == 'active'

    def timer_state(self):
        if self.live:
            enabled = self.run('systemctl', 'is-enabled', TIMER, check=False).stdout.strip() == 'enabled'
            return {'enabled': enabled, 'active': self.service_active(TIMER)}
        link = self.at(f'{UNIT_DIR}/timers.target.wants/{TIMER}')
        return {'enabled': link.is_symlink(), 'active': link.is_symlink()}

    def healthy(self, cfg):
        for _ in range(120):
            try:
                if isinstance(self.api_state(cfg).get('power'), dict):
                    return
            except OSError:
                pass
            time.sleep(0.25)
        raise RuntimeError('the host did not become ready after its start')

    # -- changing it ------------------------------------------------------
    def write_unit(self, name, text):
        dest = self.at(f'{UNIT_DIR}/{name}')
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_name(dest.name + '.strehl-new')
        try:
            tmp.write_text(text)
            os.chmod(tmp, 0o644)
            os.replace(tmp, dest)
        finally:
            tmp.unlink(missing_ok=True)

    def put_binary(self, source, name):
        dest = self.at(f'{PACKAGE}/{name}')
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_name(name + '.strehl-new')
        # Review of lane linux: a copy that fails (a full disk) leaves no
        # half-written file, so there is room to put the old one back.
        try:
            shutil.copy2(source, tmp)
            os.chmod(tmp, 0o755)
            os.replace(tmp, dest)
        finally:
            tmp.unlink(missing_ok=True)

    def make_programs_dir(self):
        path = self.at(HOLD_PROGRAMS)
        path.mkdir(parents=True, exist_ok=True)
        for p in (path.parent, path):
            os.chown(p, 0, 0)
            os.chmod(p, 0o755)

    def programs_dir_ok(self):
        path = self.at(HOLD_PROGRAMS)
        ok = True
        for p in (path.parent, path):
            if not p.is_dir():
                return False
            st = p.stat()
            ok &= st.st_uid == 0 and st.st_gid == 0 and (st.st_mode & 0o7777) == 0o755
        return ok

    def enable_timer(self):
        if self.live:
            self.run('systemctl', 'enable', '--now', TIMER)
        else:
            link = self.at(f'{UNIT_DIR}/timers.target.wants/{TIMER}')
            link.parent.mkdir(parents=True, exist_ok=True)
            if not link.is_symlink():
                link.symlink_to(f'{UNIT_DIR}/{TIMER}')

    def disable_timer(self):
        if self.live:
            self.run('systemctl', 'disable', '--now', TIMER, check=False)
        else:
            link = self.at(f'{UNIT_DIR}/timers.target.wants/{TIMER}')
            if link.is_symlink():
                link.unlink()

    def verify_units(self, units):
        """systemd-analyze verify on copies, before anything is placed."""
        with tempfile.TemporaryDirectory(prefix='strehl-units-') as d:
            for name, text in units.items():
                if not self.live:
                    # `verify --root` needs a whole system's units; in an
                    # alternate root the copies name its programs instead.
                    text = text.replace(PACKAGE + '/', str(self.at(PACKAGE)) + '/')
                (P(d) / name).write_text(text)
            argv = ['systemd-analyze', 'verify', '--man=no']
            r = self.run(*argv, *(str(P(d) / n) for n in units), check=False)
            out = (r.stdout + r.stderr).strip()
            if r.returncode or out:
                raise Refused(f'systemd-analyze verify refused the units: {out[-800:]}')

    def daemon_reload(self):
        if self.live:
            self.run('systemctl', 'daemon-reload')

    def heartbeat(self, cfg, since, wait_s):
        """Waits for a pass of the watchdog after `since` (its heartbeat in the records folder)."""
        path = self.at(cfg['transfer']['state_directory']) / 'holds' / 'watchdog.heartbeat'
        end = time.monotonic() + wait_s
        while True:
            if path.is_file() and path.stat().st_mtime >= since:
                return True
            if time.monotonic() >= end:
                return False
            time.sleep(1)


def install(h):
    spec = h.spec
    started = time.time()
    units = spec['units']
    digests = spec['digests']
    cfg = h.config()
    state = cfg['transfer']['state_directory']
    # The watchdog's unit names the records folder; it must be this host's.
    if f'--hold-watchdog {state.rstrip("/")}/holds ' not in units[WATCHDOG_SERVICE]:
        raise Refused(f'{WATCHDOG_SERVICE} does not sweep {state}/holds, this host\'s hold records')
    h.idle(cfg)
    h.verify_units(units)
    h.act('verify units with systemd-analyze: passed')

    installed = {n: sha(h.at(f'{PACKAGE}/{n}')) for n in NAMES}
    replace = [n for n in NAMES if installed[n] != digests[n]]
    unit_changes = [u for u, text in units.items()
                    if not h.at(f'{UNIT_DIR}/{u}').is_file() or h.at(f'{UNIT_DIR}/{u}').read_text() != text]
    programs_ok = h.programs_dir_ok()
    timer = h.timer_state()
    timer_on = timer['enabled'] and timer['active']
    if not (replace or unit_changes or not programs_ok or not timer_on):
        h.act('nothing to change: binaries, units, hold programs folder and timer are as asked')
        return {'changed': False, 'sha256': installed, 'timer': timer}

    if not h.dry and h.live:
        stage = P(spec['stage'])
        for n in NAMES:
            if sha(stage / n) != digests[n]:
                raise Refused(f'the staged {n} is not the one sent')

    # Keep what is there before anything changes.
    stamp = spec['stamp']
    if not h.dry:
        start_log(h.at(f'/root/strehl-deploy-{stamp}.log'))
    backup = h.at(f'/root/{BACKUP_PREFIX}{stamp}')
    manifest = {'stamp': stamp, 'binaries': {n: installed[n] for n in NAMES},
                'units': {u: h.at(f'{UNIT_DIR}/{u}').is_file() for u in units},
                'timer': timer, 'programs_dir_existed': h.at(HOLD_PROGRAMS).is_dir()}

    def keep():
        # Review of lane linux: made under another name and renamed when
        # complete, so a backup cut short (a full disk) is never taken for
        # one by `rollback --latest`.
        partial = backup.with_name(backup.name + '.partial')
        try:
            partial.mkdir(mode=0o700, parents=True)
            for n in NAMES:
                if installed[n]:
                    shutil.copy2(h.at(f'{PACKAGE}/{n}'), partial / n)
            for u, existed in manifest['units'].items():
                if existed:
                    shutil.copy2(h.at(f'{UNIT_DIR}/{u}'), partial / u)
            (partial / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
            os.rename(partial, backup)
        finally:
            shutil.rmtree(partial, ignore_errors=True)
    h.act(f'keep the previous binaries and units in {backup}', keep)

    stopped = False
    try:
        for u in unit_changes:
            h.act(f'{"update" if manifest["units"][u] else "install"} {UNIT_DIR}/{u}',
                  lambda u=u: h.write_unit(u, units[u]))
        if unit_changes:
            h.act('systemctl daemon-reload', h.daemon_reload)
        if not programs_ok:
            h.act(f'create {HOLD_PROGRAMS} (root:root, 0755)', h.make_programs_dir)
        if replace:
            if h.live:
                def stop():
                    # Review of lane linux: look again just before the stop
                    # (a capture may have started since the first look).
                    h.idle(cfg)
                    h.run('systemctl', 'stop', SERVICE)
                h.act(f'stop {SERVICE}', stop)
                stopped = not h.dry
                if not h.dry:
                    h.idle(cfg)
            source = P(spec['stage']) if spec.get('stage') else None
            for n in replace:
                h.act(f'replace {PACKAGE}/{n} ({(installed[n] or "absent")[:12]} -> {digests[n][:12]})',
                      lambda n=n: h.put_binary(source / n, n))
            if h.live:
                def start():
                    h.run('systemctl', 'start', SERVICE)
                    h.healthy(cfg)
                h.act(f'start {SERVICE} and wait until it answers', start)
                stopped = False
        if not timer_on:
            h.act(f'systemctl enable --now {TIMER}', h.enable_timer)
    except BaseException:
        if not h.dry:
            say('ACTION a step failed: putting back what was there')
            restore(h, backup, manifest, cfg, was_stopped=stopped)
        raise
    result = {'changed': True, 'backup': str(backup), 'replaced': replace, 'units': unit_changes,
              'sha256': {n: sha(h.at(f'{PACKAGE}/{n}')) for n in NAMES}, 'timer': h.timer_state()}
    if not h.dry and h.live:
        result['watchdog_heartbeat'] = h.heartbeat(cfg, started, 45)
    return result


def restore(h, backup, manifest, cfg, was_stopped):
    """Puts back what `backup` holds; undoes what its deploy added. Every step is tried, a
    failure recorded and the next step taken, and the host is started at the end whatever
    failed (review of lane linux). Returns (binaries put back, failures)."""
    failures = []
    binaries = [n for n in NAMES if (backup / n).is_file()
                and sha(backup / n) != sha(h.at(f'{PACKAGE}/{n}'))]
    if binaries and h.live and not was_stopped:
        h.attempt(f'stop {SERVICE}', lambda: h.run('systemctl', 'stop', SERVICE), failures)
    for n in binaries:
        h.attempt(f'put back {PACKAGE}/{n} from {backup}', lambda n=n: h.put_binary(backup / n, n), failures)
    timer = manifest.get('timer')
    if timer is not None and not (timer['enabled'] and timer['active']):
        h.attempt(f'systemctl disable --now {TIMER} (it was not running before)', h.disable_timer, failures)
    for u, existed in (manifest.get('units') or {}).items():
        current = h.at(f'{UNIT_DIR}/{u}')
        if existed and (not current.is_file() or current.read_text() != (backup / u).read_text()):
            h.attempt(f'put back {UNIT_DIR}/{u}', lambda u=u: h.write_unit(u, (backup / u).read_text()), failures)
        elif not existed and current.is_file():
            h.attempt(f'remove {UNIT_DIR}/{u} (it was not there before)', current.unlink, failures)
    h.attempt('systemctl daemon-reload', h.daemon_reload, failures)
    if h.live and (binaries or was_stopped or not h.service_active(SERVICE)):
        def start():
            h.run('systemctl', 'start', SERVICE)
            h.healthy(cfg)
        h.attempt(f'start {SERVICE} and wait until it answers', start, failures)
    if not manifest.get('programs_dir_existed', True):
        h.act(f'leave {HOLD_PROGRAMS} in place (empty folders are harmless; remove by hand if wanted)')
    return binaries, failures


def check_backup(backup, manifest):
    """Refuses a deploy's backup whose binaries are not those its manifest names."""
    for n, digest in (manifest.get('binaries') or {}).items():
        if digest and sha(backup / n) != digest:
            raise Refused(f'{backup / n} is not the binary the backup recorded; not put back')


def rollback(h):
    spec = h.spec
    if spec.get('backup'):
        backup = h.at(spec['backup'])
    else:
        # A deploy's backup is complete only with its manifest (review of lane linux).
        found = sorted(p for p in h.at('/root').glob(BACKUP_PREFIX + '*')
                       if p.name[len(BACKUP_PREFIX):].isdigit() and (p / 'manifest.json').is_file())
        if not found:
            raise Refused(f'no complete {BACKUP_PREFIX}* folder in /root')
        backup = found[-1]
    if not backup.is_dir():
        raise Refused(f'{backup} is not a folder')
    manifest_path = backup / 'manifest.json'
    # An older deploy's backup (binaries only) is put back as binaries only.
    manifest = json.loads(manifest_path.read_text()) if manifest_path.is_file() else {}
    check_backup(backup, manifest)
    cfg = h.config()
    h.idle(cfg)
    if not h.dry:
        start_log(h.at(f'/root/strehl-deploy-{spec["stamp"]}.log'))
    h.act(f'roll back to {backup}')
    put_back, failures = restore(h, backup, manifest, cfg, was_stopped=False)
    result = {'backup': str(backup), 'put_back': put_back,
              'sha256': {n: sha(h.at(f'{PACKAGE}/{n}')) for n in NAMES}, 'timer': h.timer_state()}
    if failures:
        raise RuntimeError('rollback steps failed: ' + '; '.join(failures))
    return result


def main(spec):
    h = Host(spec)
    lock = None
    if not h.dry:
        keep_going_when_hung_up()
    try:
        if not h.dry:
            # The host's configuration file is the lock: always there, read
            # here anyway, and locking it creates nothing.
            lock = open(h.at(LOCK), 'rb')
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise Refused('another deploy or rollback is running on this machine')
        result = install(h) if spec['mode'] == 'install' else rollback(h)
        result['ok'] = True
    except Refused as e:
        result = {'ok': False, 'refused': str(e)}
    except Exception as e:  # a step failed; install has put back what was there
        import traceback
        say(traceback.format_exc().rstrip())
        result = {'ok': False, 'failed': f'{type(e).__name__}: {e}'}
    finally:
        # The staged copies in the SSH user's home go, whatever happened.
        if not h.dry and h.live and spec['mode'] == 'install' and spec.get('stage'):
            shutil.rmtree(spec['stage'], ignore_errors=True)
    result['dry'] = h.dry
    result['actions'] = h.actions
    say('RESULT ' + json.dumps(result))
    return 0 if result['ok'] else 2


def holds_on(state):
    """Fifteenth reading of hold-state (rig trap): the holds in a host's state that may be on and so
    block a deploy: held, releasing, failing (its release not done) or unknown (its desktop lost). A
    record already released, dismissed or run without a check does not."""
    holds = state.get('holds') or {}
    on = [a.get('name') for a in (holds.get('active') or [])
          if a.get('state') in ('held', 'releasing', 'failing', 'unknown')]
    # Sixteenth reading (d): a stand being applied refuses as an applied hold does.
    if holds.get('applying'):
        on.insert(0, 'holds being applied')
    return on


if __name__ == '__main__':
    plan = json.loads(SPEC_JSON) if SPEC_JSON else json.loads(P(sys.argv[1]).read_text())
    sys.exit(main(plan))
