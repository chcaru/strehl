"""The owner's heating hold (desktop side of a `command` hold, `on: desktop`): the furnace kept quiet for a
capture, and afterwards exactly the setting found put back. Installed copy:
%LOCALAPPDATA%\\Strehl\\hold-programs\\heating-hold.py, named by the owner's %LOCALAPPDATA%\\Strehl\\holds.json.
Lane qf-holdrestore (2026-12-20) replaces the earlier version, whose release always wrote one fixed setting.

    heating-hold.py hold       reads the thermostat and records what it found in a state file beside this program
                               (written before anything is changed), prints the found mode/target as the token,
                               then lowers the target to the hold target only when the mode is Heat and the target
                               is above it. It never raises a target and never changes the mode. With a state file
                               already there (a hold not yet released), that file is kept as it is.
    heating-hold.py release    follows the state file alone. No state file: nothing is held by this program, so
                               nothing is written (exit 0). With one: the thermostat is read; if it reads the found
                               setting, the file goes; if it reads what the hold left, the found target is written
                               back and read back, and only then the file goes; if it reads anything else (changed
                               by hand during the hold), nothing is written and the file goes. A read or write that
                               fails keeps the file and exits non-zero, so a later release finishes the job.
    heating-hold.py check      exit 0 held (a state file, and the thermostat reads what the hold left), 1 released
                               (no state file, or the thermostat no longer reads what the hold left), 2 unknown
                               (unreadable thermostat, or an unreadable state file)

The token (an extra argument, or STREHL_HOLD_TOKEN) is logged and never used to decide a write. Mode and target
are written by t6-heat-target.py beside this file (the owner's pairing, never printed). Readings come from the
owner's thermostat script, which prints readings only. One line per call goes to heating-hold.log beside this file.

Exit codes: hold 0 held, 3 thermostat unreadable (nothing written, no state file), 4 the write failed or did not
read back, 5 the state file is unreadable (nothing written); release 0 released or nothing to do, 4 the read or the
write failed (state file kept), 5 the state file is unreadable (nothing written, the file kept); check 0, 1, 2 above.
Any command: 6 (check: 2) when another call kept the lock past LOCK_WAIT_S (nothing read or written).
"""
import json
import os
import pathlib
import subprocess
import sys
import time

T6_DIR = r'C:\Users\chris\Documents\Codex\2026-11-25\ar\work'
T6_PY = T6_DIR + r'\homekit-venv\Scripts\python.exe'
HERE = pathlib.Path(__file__).resolve().parent
LOG = HERE / 'heating-hold.log'
STATE = HERE / 'heating-hold.state.json'
LOCK = HERE / 'heating-hold.lock'
HELPER = HERE / 't6-heat-target.py'

HEAT = 1                 # HomeKit's target mode for Heat
HOLD_C = 15.0            # the hold target: the furnace stays off while the room is above it
NEAR_C = 0.3             # two targets this close are the same setting
WRITABLE_C = (10.0, 23.0)  # the targets t6-heat-target.py accepts
STATE_SCHEMA = 'heating-hold-state-v1'
LOCK_WAIT_S = 30         # then the call gives up: exit 6 (check: 2), nothing read or written


# ------------------------------------------------------------------ the two outside calls
def read_thermostat():
    """(exit code, reading or None): the owner's script's read."""
    p = subprocess.run([T6_PY, '-I', '-B', '-u', r'.\t6_local.py', 'read'], cwd=T6_DIR, capture_output=True,
                       text=True, timeout=50)
    out = p.stdout.strip().splitlines()
    reading = None
    if out:
        try:
            reading = json.loads(out[-1])['thermostat']
        except (ValueError, KeyError, TypeError):
            reading = None
    return p.returncode, reading


def write_heat_target(c):
    """(exit code, reading after the write or None): mode Heat and target `c` in one request, read back."""
    p = subprocess.run([T6_PY, '-I', '-B', str(HELPER), str(c)], capture_output=True, text=True, timeout=60)
    try:
        r = json.loads(p.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        r = None
    return p.returncode, r


# ------------------------------------------------------------------ small helpers
def note(**kw):
    try:
        with LOG.open('a') as f:
            f.write(json.dumps({'unix_ms': int(time.time() * 1000), 'local': time.strftime('%Y-%m-%d %H:%M:%S'),
                                **kw}) + '\n')
    except OSError:
        pass


def pair(r):
    """(mode, target) of a reading; None when it lacks either."""
    if not r:
        return None
    mode, target = r.get('selected_mode'), r.get('target_c')
    try:
        return int(mode), (None if target is None else float(target))
    except (TypeError, ValueError):
        return None


def same(a, b):
    """Two (mode, target) pairs are the same setting."""
    if a is None or b is None or a[0] != b[0]:
        return False
    if a[1] is None or b[1] is None:
        return a[1] is None and b[1] is None
    return abs(a[1] - b[1]) < NEAR_C


def read_pair():
    try:
        rc, r = read_thermostat()
    except Exception as e:  # noqa: BLE001 - a time-out or a missing program is an unreadable thermostat
        return None, repr(e)[:200]
    p = pair(r) if rc == 0 else None
    return p, (None if p else 'unreadable (exit %s)' % rc)


class BadState(Exception):
    pass


def load_state():
    """The state file's record, None when there is none; BadState when it cannot be trusted."""
    try:
        text = STATE.read_text()
    except FileNotFoundError:
        return None
    except OSError as e:
        raise BadState(repr(e)[:200])
    try:
        s = json.loads(text)
        assert s['schema'] == STATE_SCHEMA
        found = (int(s['found_mode']), None if s['found_target_c'] is None else float(s['found_target_c']))
        hold = None if s['hold_target_c'] is None else float(s['hold_target_c'])
    except (ValueError, KeyError, TypeError, AssertionError):
        raise BadState('not a state record')
    # Only the two shapes `hold` writes are trusted: no lowering (hold None), or Heat found inside the
    # writable range and above the hold target, lowered to exactly HOLD_C. Anything else is not written from.
    if hold is not None and not (hold == HOLD_C and found[0] == HEAT and found[1] is not None
                                 and HOLD_C + NEAR_C < found[1] and WRITABLE_C[0] <= found[1] <= WRITABLE_C[1]):
        raise BadState('a state record this program would not have written')
    return {'found': found, 'hold_target_c': hold}


def left_by_hold(s):
    """What the hold leaves on the thermostat: Heat at the hold target, or the found setting untouched."""
    return (HEAT, s['hold_target_c']) if s['hold_target_c'] is not None else s['found']


def write_state(found, hold_target):
    tmp = STATE.with_name(STATE.name + '.tmp')
    with tmp.open('w') as f:
        json.dump({'schema': STATE_SCHEMA, 'found_mode': found[0], 'found_target_c': found[1],
                   'hold_target_c': hold_target, 'written_unix_ms': int(time.time() * 1000)}, f)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, STATE)
    # The rename itself flushed before the thermostat is written: a power cut must not keep the write and
    # lose the record of what was found.
    with STATE.open('r+b') as f:
        os.fsync(f.fileno())


def drop_state():
    try:
        STATE.unlink()
    except FileNotFoundError:
        pass


def keep_aside_once():
    """A copy of an unreadable state file for a person to look at; the file itself stays where it is."""
    aside = STATE.with_name(STATE.name + '.bad')
    if not aside.exists():
        try:
            aside.write_bytes(STATE.read_bytes())
        except OSError:
            pass


class Lock:
    """One call at a time (the product may run a check beside a release); the operating system frees it if the
    process dies."""

    def __enter__(self):
        self.f = open(LOCK, 'a+')
        end = time.monotonic() + LOCK_WAIT_S
        while True:
            try:
                if os.name == 'nt':
                    import msvcrt
                    self.f.seek(0)
                    msvcrt.locking(self.f.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(self.f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                return self
            except OSError:
                if time.monotonic() > end:
                    raise
                time.sleep(0.2)

    def __exit__(self, *exc):
        try:
            if os.name == 'nt':
                import msvcrt
                self.f.seek(0)
                msvcrt.locking(self.f.fileno(), msvcrt.LK_UNLCK, 1)
        except OSError:
            pass
        self.f.close()


# ------------------------------------------------------------------ the three commands
def token_given():
    return sys.argv[2] if len(sys.argv) > 2 else os.environ.get('STREHL_HOLD_TOKEN')


def hold():
    try:
        s = load_state()
    except BadState as e:
        keep_aside_once()
        note(op='hold', error='state file unreadable: nothing written', detail=str(e))
        return 5
    now, why = read_pair()
    if now is None:
        note(op='hold', error=why, state_file=s is not None)
        return 3
    if s is None:
        # The found setting is recorded before anything is changed.
        found = now
        # Lowered only from Heat, and only from a target the helper can write back (it refuses outside
        # WRITABLE_C): a hold that could not be put back is not made.
        target = HOLD_C if (found[0] == HEAT and found[1] is not None and found[1] > HOLD_C + NEAR_C
                            and WRITABLE_C[0] <= found[1] <= WRITABLE_C[1]) else None
        write_state(found, target)
        s = {'found': found, 'hold_target_c': target}
        kept = False
    else:
        kept = True
    print('%s/%s' % (s['found'][0], s['found'][1]), flush=True)
    want = left_by_hold(s)
    if same(now, want):
        note(op='hold', found=list(s['found']), state_kept=kept, wrote=False, now=list(now), ok=True)
        return 0
    if kept and not same(now, s['found']):
        # An earlier hold's record, and the thermostat reads neither what it found nor what it left: changed by
        # hand since. Nothing is written over a hand's setting; the release clears the record.
        note(op='hold', found=list(s['found']), state_kept=True, wrote=False, now=list(now),
             error='changed by hand since the earlier hold: nothing written', ok=False)
        return 4
    # Here the thermostat reads the found setting and the hold lowers it (want is Heat at the hold target).
    try:
        rc, r = write_heat_target(s['hold_target_c'])
    except Exception as e:  # noqa: BLE001
        rc, r = None, None
        note(op='hold', error='write raised', detail=repr(e)[:200])
    ok = rc == 0 and same(pair(r), want)
    note(op='hold', found=list(s['found']), state_kept=kept, wrote=True, set_exit=rc, read_back=r, ok=ok)
    return 0 if ok else 4


def release():
    tok = token_given()
    try:
        s = load_state()
    except BadState as e:
        keep_aside_once()
        note(op='release', token=tok, error='state file unreadable: nothing written', detail=str(e))
        return 5
    if s is None:
        note(op='release', token=tok, state_file=False, wrote=False, ok=True)
        return 0
    now, why = read_pair()
    if now is None:
        note(op='release', token=tok, found=list(s['found']), error=why, state_kept=True)
        return 4
    if same(now, s['found']):
        drop_state()
        note(op='release', token=tok, found=list(s['found']), wrote=False, now=list(now), ok=True,
             why='reads the found setting')
        return 0
    if not same(now, left_by_hold(s)):
        drop_state()
        note(op='release', token=tok, found=list(s['found']), wrote=False, now=list(now), ok=True,
             why='changed by hand during the hold: left as it is')
        return 0
    # Reads what the hold left, which differs from the found setting: the hold lowered the target, so the found
    # mode was Heat and its target is written back.
    try:
        rc, r = write_heat_target(s['found'][1])
    except Exception as e:  # noqa: BLE001
        rc, r = None, None
        note(op='release', error='write raised', detail=repr(e)[:200])
    ok = rc == 0 and same(pair(r), s['found'])
    if ok:
        drop_state()
    note(op='release', token=tok, found=list(s['found']), wrote=True, set_exit=rc, read_back=r, ok=ok,
         state_kept=not ok)
    return 0 if ok else 4


def check():
    try:
        s = load_state()
    except BadState as e:
        note(op='check', error='state file unreadable', detail=str(e))
        return 2
    now, why = read_pair()
    if now is None:
        note(op='check', error=why, state_file=s is not None)
        return 2
    if s is None:
        note(op='check', state_file=False, now=list(now), exit=1)
        return 1
    code = 0 if same(now, left_by_hold(s)) else 1
    note(op='check', state_file=True, now=list(now), exit=code)
    return code


def main():
    op = sys.argv[1] if len(sys.argv) > 1 else ''
    fn = {'hold': hold, 'release': release, 'check': check}.get(op)
    if fn is None:
        return 2
    try:
        lock = Lock().__enter__()
    except OSError as e:
        # Another call kept the lock past the wait. Nothing was read or written. Not Python's exit 1, which
        # `check` would report as "released".
        note(op=op, error='busy: another call holds the lock', detail=repr(e)[:200])
        return 2 if op == 'check' else 6
    try:
        return fn()
    finally:
        lock.__exit__(None, None, None)


if __name__ == '__main__':
    sys.exit(main())
