#!/usr/bin/env python3
"""Renew the camera host's pairing key on the PC and on the Pi (lane qf-key, 2026-12-18).

Written in phase 1 and NOT run. Run it only on the root's word. Plan: ../qf-key.md.

    python renew-pairing-key.py check    --host PI [ssh options]   reads only; changes nothing
    python renew-pairing-key.py renew    --host PI [ssh options] [--provision DIR] [--allow-open-desktop]
    python renew-pairing-key.py status   --host PI [ssh options]   which key the Pi holds: old, new, neither
    python renew-pairing-key.py rollback --host PI [ssh options] --stamp STAMP
    python renew-pairing-key.py copies   --under DIR                names of files that may hold a copy

SSH options, as tools/sony-control/deploy-pi.py takes them: --user (strehl), --identity FILE,
--known-hosts FILE, --host-key-alias NAME. The PC's settings file is --settings (default
%LOCALAPPDATA%/Strehl/capture.json).

What it never does:
- print, log or echo a key, old or new. Keys live only in this process's memory and in the
  Python source sent over SSH on standard input; no key is on a command line. Every line it
  prints passes through `say`, which blanks both keys. The Pi's address is never printed either.
- power the camera, the lamp or the heating. It changes two files (three or four with
  --provision) and restarts one service on the Pi (`strehl-capture.service`). It refuses while
  a plug reads on.
- run while a capture, a scheduled stack, a heating hold or any other hold is in progress.
  The host's own state says so (the same reading tools/sony-control/pi-install.py uses before a
  deploy), and so do the PC's desktop hold records and watchdog helpers.

The new key: 24 bytes from the operating system's random source (`secrets.token_hex`), written
as 48 lower-case hex digits, the form the host requires (crates/strehl-capture/src/remote.rs:73).

Backups, each beside its original, in the owner's own private folders:
- PC: `<settings folder>/capture.json.key-renewal-<STAMP>.bak`
- Pi: `/etc/strehl-capture/headless.json.key-renewal-<STAMP>.bak` (owner strehl, mode 0600)
- with --provision DIR: `DIR/headless.json.key-renewal-<STAMP>.bak`,
  `DIR/open-pi.url.key-renewal-<STAMP>.bak`
They hold the OLD key. Once the owner is content, delete them (the old key is refused by then).

Exit codes: 0 pass, 2 refused (nothing changed), 3 failed and put back, 4 failed and NOT put
back (the last lines say which side holds which key; run `status`). A rollback that puts both
sides back on the old key ends with 3. If this script dies during the Pi run, `status` says
"neither" (the new key was only in its memory and on the Pi); `rollback --stamp STAMP` (the
stamp of the PC backup) then puts back the Pi's backup when the Pi's settings differ from it in
the key alone.
"""
import argparse
import base64
import hmac
import json
import ntpath
import os
import pathlib
import re
import secrets
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

P = pathlib.Path
# Test seam (review qf-review-key): a stand-in for the Pi and for the process list. JSON with
# `transport` (argv run instead of ssh, the Pi part on its standard input), optional `drop` (argv
# used instead for the operations listed in `drop_ops`), `pi` (merged into the Pi part's SPEC:
# `config`, `lock`, `restart_timeout`) and `processes` (command lines instead of the real
# Strehl.exe list). Never set it on a real run; the script says so when it is set.
TEST = json.loads(os.environ.get('STREHL_KEY_RENEWAL_TEST') or 'null')
SECRETS = []  # every key this process has seen; `say` blanks them
HIDE = []  # the Pi's address as given and as the settings name it; `say` blanks them too
SUFFIX = '.key-renewal-{}.bak'


class Refused(Exception):
    pass


def scrub(text):
    text = str(text)
    for key in SECRETS:
        if key:
            text = text.replace(key, '<key>')
    for word in sorted(HIDE, key=len, reverse=True):
        if word:
            text = text.replace(word, '<pi>')
    return text


def say(line):
    print(scrub(line), flush=True)


def same(a, b):
    return hmac.compare_digest(str(a).encode(), str(b).encode())


# ---------------------------------------------------------------------------------------------
# The host's own reading of "busy", shared by both sides (from tools/sony-control/pi-install.py,
# Host.idle and holds_on, lines 145-167 and 482-492).
IDLE_SRC = r'''
def busy_reasons(s):
    why = []
    # Review qf-review-key: every phase Phase::active() names (model.rs), not only the deploy's
    # three; a recovery can run with no command pending and may switch the camera's plug.
    if s.get('busy') or s.get('phase') in ('capturing', 'paused', 'scanning', 'connecting',
                                           'moving', 'disconnecting', 'recovering'):
        why.append('the host is busy (%s)' % s.get('phase'))
    if s.get('connected'):
        why.append('the camera is connected')
    if ((s.get('schedule') or {}).get('job') or {}).get('stage') in ('armed', 'running'):
        why.append('a stack is scheduled')
    if (s.get('storage') or {}).get('pending_frames'):
        why.append('RAWs are pending')
    holds = s.get('holds') or {}
    on = [a.get('name') for a in (holds.get('active') or [])
          if a.get('state') in ('held', 'releasing', 'failing', 'unknown')]
    if holds.get('applying'):
        on.insert(0, 'holds being applied')
    if on:
        why.append('holds are applied (%s)' % ', '.join(map(str, on)))
    power = s.get('power') or {}
    lit = [n for n in ('camera', 'light') if (power.get(n) or {}).get('on') is True]
    if lit:
        why.append('a plug reads on (%s)' % ', '.join(lit))
    return why
'''
_shared = {}
exec(IDLE_SRC, _shared)
busy_reasons = _shared['busy_reasons']

# ---------------------------------------------------------------------------------------------
# The Pi side. Sent on standard input to `sudo python3 -`, after a line `SPEC_JSON = '...'` and
# IDLE_SRC. One run does one operation to its end: it ignores a dropped SSH session (SIGHUP), and
# a renewal that fails after its write puts the old file back and restarts the host on it.
PI_SRC = r'''
import fcntl, hmac, json, os, signal, subprocess, time, urllib.error, urllib.request
SPEC = json.loads(SPEC_JSON)
CONFIG = SPEC.get('config') or '/etc/strehl-capture/headless.json'  # `config`: test seam only
LOCK = SPEC.get('lock') or '/run/strehl-key-renewal.lock'  # `lock`: test seam only
SERVICE = 'strehl-capture.service'
KEYS = [k for k in (SPEC.get('old'), SPEC.get('new')) if k]
HELD = []  # review qf-review-key: the deploy lock, kept on each new settings file as placed


class Refused(Exception):
    pass


def scrub(t):
    t = str(t)
    for k in KEYS:
        t = t.replace(k, '<key>')
    return t


def same(a, b):
    return hmac.compare_digest(str(a).encode(), str(b).encode())


def read_cfg(path=CONFIG):
    raw = open(path, 'rb').read()
    return raw, json.loads(raw)


def state(cfg, key):
    port = str(cfg.get('bind') or '0.0.0.0:8787').rsplit(':', 1)[1]
    req = urllib.request.Request('http://127.0.0.1:%s/api/state' % port,
                                 headers={'Authorization': 'Bearer ' + key})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(req, timeout=3) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as e:
        return e.code, None
    except OSError:
        return None, None


def active():
    r = subprocess.run(['systemctl', 'is-active', SERVICE], capture_output=True, text=True)
    return r.stdout.strip() == 'active'


def idle(cfg, key):
    t = cfg['transfer']
    ram, queue = t['ram_directory'], t['state_directory']
    if os.path.isdir(ram) and os.listdir(ram):
        raise Refused('RAWs are waiting in the RAM folder')
    pending = os.path.join(queue, 'pending-transfers')
    if os.path.exists(os.path.join(queue, 'pending-transfer.json')) or (
            os.path.isdir(pending) and os.listdir(pending)):
        raise Refused('RAWs are waiting to be sent')
    if not active():
        raise Refused('the host service is not running')
    code, s = state(cfg, key)
    if code != 200 or not isinstance(s, dict):
        raise Refused('the host did not answer its own key (HTTP %s)' % code)
    why = busy_reasons(s)
    if why:
        raise Refused('; '.join(why))


def ready(cfg, key, tries=160):
    for _ in range(tries):
        code, s = state(cfg, key)
        if code == 200 and isinstance(s, dict) and isinstance(s.get('camera_revision'), int):
            return s
        time.sleep(0.25)
    return None


def restart():
    subprocess.run(['systemctl', 'restart', SERVICE], check=True, capture_output=True,
                   timeout=SPEC.get('restart_timeout') or 330)


def write_like(path, data, like):
    st = os.stat(like)
    tmp = path + '.key-renewal-new'
    if os.path.exists(tmp):
        os.unlink(tmp)
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        os.write(fd, data)
        os.fsync(fd)
    finally:
        os.close(fd)
    os.chown(tmp, st.st_uid, st.st_gid)
    os.chmod(tmp, 0o600 if path != CONFIG else st.st_mode & 0o7777)
    if path == CONFIG:
        # Review qf-review-key: a deploy locks the settings file as it finds it. The lock taken
        # at the start is on the file this replaces, so the new file is locked before it is
        # placed, and stays locked until this run ends.
        f = open(tmp, 'rb')
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        HELD.append(f)
    os.replace(tmp, path)
    d = os.open(os.path.dirname(path), os.O_RDONLY)
    try:
        os.fsync(d)
    finally:
        os.close(d)


def backup_path():
    return CONFIG + '.key-renewal-%s.bak' % SPEC['stamp']


def swap(cfg, data, now_key, then_key):
    """Writes `data` over the settings and restarts the host; True when it answers
    `then_key` and refuses `now_key`."""
    write_like(CONFIG, data, CONFIG)
    restart()
    if ready(cfg, then_key) is None:
        return False
    code, _ = state(cfg, now_key)
    return code == 401


def op_check():
    raw, cfg = read_cfg()
    key = cfg.get('pairing_key', '')
    out = {'same_key': same(key, SPEC['old'])}
    idle(cfg, key)
    out['idle'] = True
    return out


def op_status():
    raw, cfg = read_cfg()
    key = cfg.get('pairing_key', '')
    held = 'old' if same(key, SPEC.get('old', '')) else (
        'new' if SPEC.get('new') and same(key, SPEC['new']) else 'neither')
    out = {'host_key': held, 'service_active': active()}
    code, s = state(cfg, key)
    out['answers_own_key'] = code == 200
    if isinstance(s, dict):
        power = s.get('power') or {}
        out['plugs_on'] = [n for n in ('camera', 'light') if (power.get(n) or {}).get('on') is True]
        out['busy'] = busy_reasons(s)
    out['backups'] = sorted(n for n in os.listdir(os.path.dirname(CONFIG)) if '.key-renewal-' in n)
    return out


def op_renew():
    old, new = SPEC['old'], SPEC['new']
    if not (len(new) == 48 and all(c in '0123456789abcdef' for c in new)) or same(old, new):
        raise Refused('the new key is not a fresh 48-digit hex key')
    raw, cfg = read_cfg()
    if not same(cfg.get('pairing_key', ''), old):
        raise Refused("the Pi's key is not the PC's key: the two sides already differ")
    idle(cfg, old)
    text = raw.decode('utf-8')
    if text.count(old) != 1:
        raise Refused('the key is not in the host settings exactly once')
    data = text.replace(old, new).encode('utf-8')
    after = json.loads(data)
    rest = lambda c: {k: v for k, v in c.items() if k != 'pairing_key'}
    if not same(after.get('pairing_key', ''), new) or rest(after) != rest(cfg):
        raise Refused('the edited host settings would differ beyond the key')
    bak = backup_path()
    if os.path.exists(bak):
        raise Refused('a backup of this stamp exists already')
    write_like(bak, raw, CONFIG)
    if open(bak, 'rb').read() != raw:
        raise Refused('the backup does not read back equal')
    written = restarted = False
    try:
        # Review qf-review-key: each flag is set before its step. A write that fails after its
        # rename, or a restart that times out or exits non-zero after stopping the host, has
        # still changed something; putting back is harmless when the step did nothing.
        written = True
        write_like(CONFIG, data, CONFIG)
        idle(cfg, old)  # once more, just before the restart (as pi-install does)
        restarted = True
        restart()
        if ready(cfg, new) is None:
            raise RuntimeError('the host did not answer the new key after its restart')
        code, _ = state(cfg, old)
        if code != 401:
            raise RuntimeError('the old key was not refused (HTTP %s)' % code)
        return {'changed': True, 'backup': os.path.basename(bak), 'new_accepted': True,
                'old_refused': True}
    except BaseException as e:
        out = {'ok': False, 'failed': scrub('%s: %s' % (type(e).__name__, e)),
               'backup': os.path.basename(bak)}
        if written:
            try:
                write_like(CONFIG, raw, CONFIG)
                if restarted:
                    restart()
                    out['restored'] = ready(cfg, old) is not None
                else:
                    out['restored'] = True
            except BaseException as e2:
                out['restored'] = False
                out['restore_failed'] = scrub('%s: %s' % (type(e2).__name__, e2))
        else:
            out['restored'] = True
        return out


def op_restore():
    old, new = SPEC['old'], SPEC.get('new')
    bak = backup_path()
    braw, bcfg = read_cfg(bak)
    if not same(bcfg.get('pairing_key', ''), old):
        raise Refused('the backup does not hold the old key')
    raw, cfg = read_cfg()
    key = cfg.get('pairing_key', '')
    if same(key, old):
        return {'host_key': 'old', 'already': True}
    if key:
        KEYS.append(key)
    # Review qf-review-key: a renewal whose PC side was killed leaves the new key only here.
    # The backup of this stamp is put back when the settings differ from it in the key alone.
    rest = lambda c: {k: v for k, v in c.items() if k != 'pairing_key'}
    if not (new and same(key, new)) and rest(cfg) != rest(bcfg):
        raise Refused('the Pi holds neither key and its settings differ from the backup beyond '
                      'the key; not touched')
    idle(cfg, key)
    if not swap(cfg, braw, key, old):
        return {'ok': False, 'failed': 'the host did not come back on the old key',
                'host_key': 'old (file)'}
    return {'host_key': 'old', 'restored': True}


def take(path, wait_s, why):
    f = open(path, 'a+b' if path == LOCK else 'rb')
    end = time.monotonic() + wait_s
    while True:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return f
        except BlockingIOError:
            if time.monotonic() >= end:
                raise Refused(why)
            time.sleep(2)


def main():
    signal.signal(signal.SIGHUP, signal.SIG_IGN)
    locks = []
    try:
        # This script's own runs, one at a time, on a file that is never replaced: a status
        # asked while a renewal still runs (its SSH dropped) waits for its end.
        locks.append(take(LOCK, 400, 'another key renewal run is still going'))
        if SPEC['op'] in ('renew', 'restore'):
            # Deploys and rollbacks lock the settings file (pi-install.py). The lock is on the
            # file as opened; the renewal replaces it, so the root starts no deploy meanwhile.
            locks.append(take(CONFIG, 0, 'a deploy or rollback is running on the Pi'))
        result = {'check': op_check, 'status': op_status, 'renew': op_renew,
                  'restore': op_restore}[SPEC['op']]()
        result.setdefault('ok', True)
    except Refused as e:
        result = {'ok': False, 'refused': scrub(e)}
    except BaseException as e:
        result = {'ok': False, 'failed': scrub('%s: %s' % (type(e).__name__, e))}
    try:
        print('RESULT ' + json.dumps(result), flush=True)
    except Exception:
        pass


main()
'''


def pi(args, op, **spec):
    """Runs one operation on the Pi; its RESULT, or a failure without one."""
    spec.update(op=op)
    if TEST:
        spec.update(TEST.get('pi') or {})
    source = 'SPEC_JSON = %r\n' % json.dumps(spec) + IDLE_SRC + PI_SRC
    ssh = ['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=8']
    if args.identity:
        ssh += ['-i', args.identity]
    if args.known_hosts:
        ssh += ['-o', 'UserKnownHostsFile=' + args.known_hosts]
    if args.host_key_alias:
        ssh += ['-o', 'HostKeyAlias=' + args.host_key_alias]
    ssh += ['%s@%s' % (args.user, args.host), 'sudo python3 -']
    if TEST:
        ssh = TEST['drop'] if op in (TEST.get('drop_ops') or ()) else TEST['transport']
    try:
        r = subprocess.run(ssh, input=source.encode('utf-8'), capture_output=True, timeout=600)
    except subprocess.TimeoutExpired:
        return {'ok': False, 'failed': 'no answer from the Pi in 600 s', 'unknown': True}
    for line in r.stdout.decode('utf-8', 'replace').splitlines():
        if line.startswith('RESULT '):
            return json.loads(line[len('RESULT '):])
    # Review qf-review-key: scrubbed before it is cut, so that a key at the cut is not left in part.
    tail = scrub(r.stderr.decode('utf-8', 'replace').strip())[-300:]
    return {'ok': False, 'failed': 'no result from the Pi (ssh exit %d): %s' % (r.returncode, tail),
            'unknown': True}


# ---------------------------------------------------------------------------------------------
# The PC side.
def default_settings():
    return P(os.environ['LOCALAPPDATA']) / 'Strehl' / 'capture.json'


def strehl_processes():
    """(kind, pid) for each Strehl.exe. Command lines are read, never printed."""
    if TEST and 'processes' in TEST:
        return [(classify(c), i) for i, c in enumerate(TEST['processes'])]
    # Review qf-review-key: a development build (strehl-ui.exe) on the default settings too.
    ps = ("Get-CimInstance Win32_Process -Filter \"Name='Strehl.exe' OR Name='strehl-ui.exe'\" | "
          "Select-Object ProcessId,CommandLine | ConvertTo-Json -Compress")
    encoded = base64.b64encode(ps.encode('utf-16-le')).decode()
    r = subprocess.run(['powershell', '-NoProfile', '-NonInteractive', '-EncodedCommand', encoded],
                       capture_output=True, text=True, timeout=60)
    if r.returncode:
        raise Refused('could not list the Strehl processes')
    text = r.stdout.strip()
    rows = json.loads(text) if text else []
    rows = [rows] if isinstance(rows, dict) else rows
    return [(classify(row.get('CommandLine') or ''), row.get('ProcessId')) for row in rows]


def classify(cmd):
    low = cmd.lower()
    if '--capture-receiver' in low:
        return 'receiver'
    if '--hold-watchdog' in low:
        return 'hold-watchdog'
    if '--engine-worker' in low or '--mcp' in low:
        return 'helper'
    # Review qf-review-key: the value is compared as a path, not as text. A relative value, or the
    # default file written another way (forward slashes, `..`, a junction), is the owner's.
    m = re.search(r'--capture-settings\s+(?:"([^"]*)"|(\S+))', cmd, re.IGNORECASE)
    if m:
        value = m.group(1) if m.group(1) is not None else m.group(2)
        if ntpath.splitdrive(value)[0] and ntpath.isabs(value) and (
                ntpath.normcase(os.path.realpath(value))
                != ntpath.normcase(os.path.realpath(str(default_settings())))):
            return 'test-desktop'  # a desktop on its own scratch settings; it holds no owner key
    return 'desktop'


def pc_preconditions(args, settings):
    kinds = strehl_processes()
    say('PC: Strehl processes: ' + (', '.join(sorted(k for k, _ in kinds)) or 'none'))
    if any(k == 'hold-watchdog' for k, _ in kinds):
        raise Refused('a desktop hold watchdog helper is running: a hold is on')
    if any(k == 'desktop' for k, _ in kinds) and not args.allow_open_desktop:
        raise Refused("the owner's desktop is open: it keeps the old key in memory and could save it "
                      'back; run this when it is closed (or pass --allow-open-desktop on the root\'s word)')
    records = settings.parent / 'holds'
    if records.is_dir() and any(records.glob('*.json')):
        raise Refused("the desktop's hold records folder holds a record: a hold is on")


def http_state(controller, key):
    req = urllib.request.Request(controller.rstrip('/') + '/api/state',
                                 headers={'Authorization': 'Bearer ' + key})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(req, timeout=5) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as e:
        return e.code, None
    except OSError:
        return None, None


def load_settings(path):
    raw = path.read_bytes()
    cfg = json.loads(raw)
    key, controller = cfg.get('pairing_key') or '', cfg.get('controller') or ''
    if not key or not controller:
        raise Refused('the PC settings have no pairing key or no Pi address')
    SECRETS.append(key)
    HIDE.extend([controller, urllib.parse.urlsplit(controller).hostname or ''])
    return raw, cfg, key, controller


def write_atomic(path, data):
    tmp = path.with_name(path.name + '.key-renewal-new')
    with open(tmp, 'wb') as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    # Review qf-review-key: Windows refuses a replace while another program (a scanner, the
    # indexer) has the file open without delete sharing; that passes, so try for a few seconds.
    # The temporary file holds a key: it goes if the replace never succeeds.
    for attempt in range(20):
        try:
            os.replace(tmp, path)
            break
        except PermissionError:
            if attempt == 19:
                try:
                    os.unlink(tmp)
                except OSError:
                    pass
                raise
            time.sleep(0.25)
    if path.read_bytes() != data:
        raise RuntimeError('%s does not read back as written' % path.name)


def swap_key(raw, old, new, field):
    """`raw` with the one occurrence of `old` replaced, checked as JSON when `field` is given."""
    text = raw.decode('utf-8')
    if text.count(old) != 1:
        return None
    data = text.replace(old, new).encode('utf-8')
    if field:
        a, b = json.loads(raw), json.loads(data)
        rest = lambda c: {k: v for k, v in c.items() if k != field}
        if not same(b.get(field, ''), new) or rest(a) != rest(b):
            return None
    return data


def backup(path, stamp):
    dest = path.with_name(path.name + SUFFIX.format(stamp))
    if dest.exists():
        raise Refused('a backup of this stamp exists already: ' + dest.name)
    shutil.copy2(path, dest)
    if dest.read_bytes() != path.read_bytes():
        raise Refused('the backup %s does not read back equal' % dest.name)
    return dest


def verify(controller, works, refused):
    """The PC reaches the host with `works`, and `refused` is refused. The plugs are read and
    reported; a plug on is an alert for the root, not a reason to change the keys again."""
    code_ok, s = http_state(controller, works)
    code_no = http_state(controller, refused)[0] if refused else 401
    ok = code_ok == 200 and isinstance(s, dict) and code_no == 401
    say('PC: the key in force opens the host: %s' % ('pass' if code_ok == 200 else 'fail'))
    if refused:
        say('PC: the other key is refused: %s' % ('pass' if code_no == 401 else 'fail'))
    if isinstance(s, dict):
        # Review qf-review-key: off only on a reading that says off. Just after a restart the
        # host has no outlet reading yet (power.rs `status`: "Waiting for outlet status"), so
        # wait for one before saying anything.
        for i in range(15):
            power = s.get('power') if isinstance(s, dict) else {}
            if power is None:
                say('PC: camera and lamp plugs: not configured on this host')
                break
            on = {n: ((power or {}).get(n) or {}).get('on') for n in ('camera', 'light')}
            if all(isinstance(v, bool) for v in on.values()) or i == 14:
                break
            time.sleep(2)
            s = http_state(controller, works)[1]
        if power is not None:
            lit = [n for n, v in on.items() if v is True]
            unread = [n for n, v in on.items() if not isinstance(v, bool)]
            say('PC: camera and lamp plugs off after: %s' % (
                'FAIL (%s on)' % ', '.join(lit) if lit else
                'UNKNOWN (no reading: %s)' % ', '.join(unread) if unread else 'pass'))
            if lit or unread:
                say('ALERT: a plug reads on or cannot be read. This script switched nothing on; '
                    'the root reads both plugs and cuts one that is on (rig-handover.md, section 2, '
                    'step 6).')
    return ok


def cmd_check(args):
    settings = args.settings
    pc_preconditions(args, settings)
    raw, cfg, old, controller = load_settings(settings)
    code, s = http_state(controller, old)
    say('PC: the PC key opens the host: %s' % ('pass' if code == 200 else 'fail (HTTP %s)' % code))
    if code == 200:
        why = busy_reasons(s)
        say('PC: host idle: %s' % ('pass' if not why else 'fail (%s)' % '; '.join(why)))
    r = pi(args, 'check', old=old)
    say('Pi: %s' % json.dumps(r))
    return 0 if code == 200 and r.get('ok') and r.get('same_key') else 2


def cmd_status(args):
    raw, cfg, key, controller = load_settings(args.settings)
    r = pi(args, 'status', old=key)
    say('Pi: %s (here "old" means the key in the PC settings now)' % json.dumps(r))
    return 0 if r.get('ok') else 4


def cmd_renew(args):
    settings = args.settings
    pc_preconditions(args, settings)
    raw, cfg, old, controller = load_settings(settings)
    code, s = http_state(controller, old)
    if code != 200:
        raise Refused('the PC key does not open the host now (HTTP %s): run status first' % code)
    why = busy_reasons(s)
    if why:
        raise Refused('; '.join(why))
    new = secrets.token_hex(24)
    SECRETS.append(new)
    if same(new, old):
        raise Refused('the random source gave the old key back')
    data = swap_key(raw, old, new, 'pairing_key')
    if data is None:
        raise Refused('the PC settings do not hold the key exactly once in pairing_key')
    stamp = time.strftime('%Y%m%d-%H%M%S')
    pc_bak = backup(settings, stamp)
    say('PC: backup %s' % pc_bak.name)

    r = pi(args, 'renew', old=old, new=new, stamp=stamp)
    if not r.get('ok'):
        say('Pi: %s' % json.dumps(r))
        if r.get('refused') or (r.get('restored') and not r.get('unknown')):
            pc_bak.unlink()  # the PC was never changed; its backup goes
            say('RESULT fail: nothing changed on either side')
            return 2 if r.get('refused') else 3
        # Unknown or not put back: the Pi's own file decides; the PC follows it.
        return follow_pi(args, settings, data, old, new, stamp)
    say('Pi: changed, new key accepted, old key refused: pass (backup %s)' % r.get('backup'))

    try:
        write_atomic(settings, data)
        say('PC: settings written with the new key: pass')
        ok = verify(controller, new, old)
    except Exception as e:
        say('PC: %s' % e)
        ok = False
    if not ok:
        say('PC: a check failed: putting both sides back')
        return put_back(args, settings, pc_bak, old, new, stamp)

    note = ''
    if args.provision:
        # Review qf-review-key: the rig is renewed by now; a failure here is not a reason to
        # report exit 4 (and to roll back a good renewal).
        try:
            provision(args.provision, old, new, stamp)
        except Exception as e:
            say('provision: failed: %s: %s' % (type(e).__name__, e))
            note = '; the provisioning copies were NOT all renewed (see above)'
    say('RESULT pass: new key on both sides%s; backups end in %s' % (note, SUFFIX.format(stamp)))
    say('Next: restart the desktop (it read the old key at its start); pair the phone again '
        "from the desktop's Phone control QR code.")
    return 0


def follow_pi(args, settings, data_new, old, new, stamp):
    """After an unclear Pi run: the Pi's own file decides, and the PC is made to hold the same
    key (from its backup, or with the new key), so the two sides agree whatever happened."""
    for _ in range(12):
        st = pi(args, 'status', old=old, new=new, stamp=stamp)
        if st.get('ok'):
            break
        time.sleep(30)
    else:
        say('RESULT fail: the Pi cannot be read. The PC settings are as they stand; run status '
            'by hand when the Pi answers.')
        return 4
    held = st.get('host_key')
    bak = settings.with_name(settings.name + SUFFIX.format(stamp))
    if held == 'old':
        if not same(json.loads(settings.read_bytes()).get('pairing_key', ''), old):
            write_atomic(settings, bak.read_bytes())
        say('RESULT fail: the Pi holds the old key, and so does the PC')
        return 3 if verify(args_controller(settings), old, new) else 4
    if held == 'new':
        write_atomic(settings, data_new)
        say('PC: the Pi holds the new key, so the PC now does too')
        if verify(args_controller(settings), new, old):
            say('RESULT pass (late): new key on both sides; backups end in %s' % SUFFIX.format(stamp))
            return 0
        return 4
    say('RESULT fail: the Pi holds neither key; the PC is not changed further. Look by hand.')
    return 4


def args_controller(settings):
    return json.loads(settings.read_bytes())['controller']


def put_back(args, settings, pc_bak, old, new, stamp):
    r = pi(args, 'restore', old=old, new=new, stamp=stamp)
    say('Pi: %s' % json.dumps(r))
    if r.get('ok') and r.get('host_key') == 'old':
        # Review qf-review-key: written only when it differs. When the PC's own write was what
        # failed, the file still holds the old key, and a second write can fail the same way.
        if not same(json.loads(settings.read_bytes()).get('pairing_key', ''), old):
            write_atomic(settings, pc_bak.read_bytes())
            say('PC: settings put back from %s' % pc_bak.name)
        ok = verify(args_controller(settings), old, new)
        say('RESULT fail, put back: %s' % ('both sides on the old key' if ok else 'CHECK BY HAND'))
        return 3 if ok else 4
    # The Pi could not be put back: the PC follows the key the Pi holds.
    data_new = swap_key(pc_bak.read_bytes(), old, new, 'pairing_key') if new else None
    return follow_pi(args, settings, data_new, old, new, stamp)


def provision(folder, old, new, stamp):
    """The provisioning copies (tools/sony-control/provision-pi.py --private DIR): a re-flashed Pi
    would otherwise come back on the old key."""
    for name, field in (('headless.json', 'pairing_key'), ('open-pi.url', None)):
        path = P(folder) / name
        if not path.is_file():
            say('provision: %s absent: skipped' % name)
            continue
        data = swap_key(path.read_bytes(), old, new, field)
        if data is None:
            say('provision: %s does not hold the old key exactly once: not changed' % name)
            continue
        b = backup(path, stamp)
        write_atomic(path, data)
        say('provision: %s renewed: pass (backup %s)' % (name, b.name))


def cmd_rollback(args):
    settings = args.settings
    pc_preconditions(args, settings)
    pc_bak = settings.with_name(settings.name + SUFFIX.format(args.stamp))
    raw, cfg, new, controller = load_settings(settings)
    braw, bcfg, old, _ = load_settings(pc_bak)
    if same(new, old):
        # Review qf-review-key: the PC never took the new key (the script was killed during the
        # Pi run). The Pi puts back its backup if its settings differ from it in the key alone.
        new = None
    return put_back(args, settings, pc_bak, old, new, args.stamp)


def cmd_copies(args):
    """Names of files that may hold a copy of the key, for the root to delete. Never opened."""
    skip = {'caps', 'target', '.git', 'node_modules'}
    names = {'capture.json', 'headless.json', 'open-pi.url'}
    for root, dirs, files in os.walk(args.under):
        dirs[:] = [d for d in dirs if d.lower() not in skip]
        for f in files:
            if f.lower() in names or '.key-renewal-' in f or f.lower().startswith('capture.json'):
                say(os.path.join(root, f))
    return 0


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('command', choices=['check', 'renew', 'status', 'rollback', 'copies'])
    p.add_argument('--host')
    p.add_argument('--user', default='strehl')
    p.add_argument('--identity')
    p.add_argument('--known-hosts')
    p.add_argument('--host-key-alias')
    p.add_argument('--settings', type=P)
    p.add_argument('--provision', type=P)
    p.add_argument('--allow-open-desktop', action='store_true')
    p.add_argument('--stamp')
    p.add_argument('--under', type=P)
    args = p.parse_args()
    args.settings = args.settings or default_settings()
    if args.command == 'copies':
        if not args.under:
            p.error('copies needs --under DIR')
        return cmd_copies(args)
    if not args.host:
        p.error('give --host')
    HIDE.append(args.host)
    if TEST:
        say('TEST SEAM ACTIVE: talking to a stand-in, not to a Pi')
    if args.command == 'rollback' and not args.stamp:
        p.error('rollback needs --stamp')
    try:
        return {'check': cmd_check, 'renew': cmd_renew, 'status': cmd_status,
                'rollback': cmd_rollback}[args.command](args)
    except Refused as e:
        say('RESULT refused: %s' % e)
        return 2
    except Exception as e:
        say('RESULT fail: %s: %s (run status)' % (type(e).__name__, e))
        return 4
    except KeyboardInterrupt:
        # Review qf-review-key: a Ctrl-C mid-run gets the same clear line, not a traceback.
        say('RESULT fail: interrupted; the Pi run, if started, goes on to its end. Run status, '
            'then rollback --stamp with the stamp of the PC backup printed above.')
        return 4


if __name__ == '__main__':
    sys.exit(main())
