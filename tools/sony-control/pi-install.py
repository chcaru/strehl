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

Every action is printed as `ACTION ...` (`would ...` in a dry run, which changes nothing); the
last line is `RESULT {json}`. Never prints the pairing key.
"""
import hashlib
import json
import os
import pathlib
import shutil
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


class Refused(Exception):
    pass


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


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
        print('ACTION ' + ('would ' if self.dry else '') + text, flush=True)
        if not self.dry and fn is not None:
            fn()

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
        tmp.write_text(text)
        os.chmod(tmp, 0o644)
        os.replace(tmp, dest)

    def put_binary(self, source, name):
        dest = self.at(f'{PACKAGE}/{name}')
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_name(name + '.strehl-new')
        shutil.copy2(source, tmp)
        os.chmod(tmp, 0o755)
        os.replace(tmp, dest)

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
    backup = h.at(f'/root/{BACKUP_PREFIX}{stamp}')
    manifest = {'stamp': stamp, 'binaries': {n: installed[n] for n in NAMES},
                'units': {u: h.at(f'{UNIT_DIR}/{u}').is_file() for u in units},
                'timer': timer, 'programs_dir_existed': h.at(HOLD_PROGRAMS).is_dir()}

    def keep():
        backup.mkdir(mode=0o700, parents=True)
        for n in NAMES:
            if installed[n]:
                shutil.copy2(h.at(f'{PACKAGE}/{n}'), backup / n)
        for u, existed in manifest['units'].items():
            if existed:
                shutil.copy2(h.at(f'{UNIT_DIR}/{u}'), backup / u)
        (backup / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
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
            print('ACTION a step failed: putting back what was there', flush=True)
            restore(h, backup, manifest, cfg, was_stopped=stopped)
        raise
    result = {'changed': True, 'backup': str(backup), 'replaced': replace, 'units': unit_changes,
              'sha256': {n: sha(h.at(f'{PACKAGE}/{n}')) for n in NAMES}, 'timer': h.timer_state()}
    if not h.dry and h.live:
        shutil.rmtree(spec['stage'], ignore_errors=True)
        result['watchdog_heartbeat'] = h.heartbeat(cfg, started, 45)
    return result


def restore(h, backup, manifest, cfg, was_stopped):
    """Puts back what `backup` holds; undoes what its deploy added."""
    binaries = [n for n in NAMES if (backup / n).is_file()
                and sha(backup / n) != sha(h.at(f'{PACKAGE}/{n}'))]
    if binaries and h.live and not was_stopped:
        h.act(f'stop {SERVICE}', lambda: h.run('systemctl', 'stop', SERVICE))
    for n in binaries:
        h.act(f'put back {PACKAGE}/{n} from {backup}', lambda n=n: h.put_binary(backup / n, n))
    timer = manifest.get('timer')
    if timer is not None and not (timer['enabled'] and timer['active']):
        h.act(f'systemctl disable --now {TIMER} (it was not running before)', h.disable_timer)
    for u, existed in (manifest.get('units') or {}).items():
        current = h.at(f'{UNIT_DIR}/{u}')
        if existed and (not current.is_file() or current.read_text() != (backup / u).read_text()):
            h.act(f'put back {UNIT_DIR}/{u}', lambda u=u: h.write_unit(u, (backup / u).read_text()))
        elif not existed and current.is_file():
            h.act(f'remove {UNIT_DIR}/{u} (it was not there before)', current.unlink)
    h.act('systemctl daemon-reload', h.daemon_reload)
    if h.live and (binaries or was_stopped or not h.service_active(SERVICE)):
        def start():
            h.run('systemctl', 'start', SERVICE)
            h.healthy(cfg)
        h.act(f'start {SERVICE} and wait until it answers', start)
    if not manifest.get('programs_dir_existed', True):
        h.act(f'leave {HOLD_PROGRAMS} in place (empty folders are harmless; remove by hand if wanted)')
    return binaries


def rollback(h):
    spec = h.spec
    if spec.get('backup'):
        backup = h.at(spec['backup'])
    else:
        found = sorted(h.at('/root').glob(BACKUP_PREFIX + '*'))
        if not found:
            raise Refused(f'no {BACKUP_PREFIX}* folder in /root')
        backup = found[-1]
    if not backup.is_dir():
        raise Refused(f'{backup} is not a folder')
    manifest_path = backup / 'manifest.json'
    # An older deploy's backup (binaries only) is put back as binaries only.
    manifest = json.loads(manifest_path.read_text()) if manifest_path.is_file() else {}
    cfg = h.config()
    h.idle(cfg)
    h.act(f'roll back to {backup}')
    put_back = restore(h, backup, manifest, cfg, was_stopped=False)
    return {'backup': str(backup), 'put_back': put_back,
            'sha256': {n: sha(h.at(f'{PACKAGE}/{n}')) for n in NAMES}, 'timer': h.timer_state()}


def main(spec):
    h = Host(spec)
    try:
        result = install(h) if spec['mode'] == 'install' else rollback(h)
        result['ok'] = True
    except Refused as e:
        result = {'ok': False, 'refused': str(e)}
    except Exception as e:  # a step failed; install has put back what was there
        import traceback
        traceback.print_exc()
        result = {'ok': False, 'failed': f'{type(e).__name__}: {e}'}
    result['dry'] = h.dry
    result['actions'] = h.actions
    print('RESULT ' + json.dumps(result), flush=True)
    return 0 if result['ok'] else 2


if __name__ == '__main__':
    plan = json.loads(SPEC_JSON) if SPEC_JSON else json.loads(P(sys.argv[1]).read_text())
    sys.exit(main(plan))
