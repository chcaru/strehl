"""The owner's heating hold (desktop side of a `command` hold, `on: desktop`): heating off for a capture, back to
Heat at the end. Installed copy: %LOCALAPPDATA%\\Strehl\\hold-programs\\heating-hold.py, named by the owner's
%LOCALAPPDATA%\\Strehl\\holds.json.

    heating-hold.py hold       prints the mode found (the token, for the record), then sets Heat with a target of
                               15 C: the furnace stays off for the capture, and a PC crash with the hold applied
                               leaves the house held at 15 C, not unheated (the thermostat has no timed hold)
    heating-hold.py release    sets Heat with a target of 21 C, whatever the token (the owner's rule). Safe to run
                               when the hold was never applied or was already released: it only sets Heat 21 C.
    heating-hold.py check      exit 0 held (Heat, target 15.5 C or less), 1 released (Heat, target 20.5 C or more),
                               2 unknown (unreadable, Off, Cool or another target)

Mode and target are written by t6-heat-target.py beside this file (the owner's pairing, never printed).

Runs the owner's thermostat script, which prints readings only. It never reads the pairing file itself and prints
no key or address. One line per call goes to heating-hold.log beside this file.
"""
import json
import pathlib
import subprocess
import sys
import time

T6_DIR = r'C:\Users\chris\Documents\Codex\2026-11-25\ar\work'
T6_PY = T6_DIR + r'\homekit-venv\Scripts\python.exe'
LOG = pathlib.Path(__file__).resolve().parent / 'heating-hold.log'


def t6(op):
    p = subprocess.run([T6_PY, '-I', '-B', '-u', r'.\t6_local.py', op], cwd=T6_DIR, capture_output=True, text=True,
                       timeout=50)
    out = p.stdout.strip().splitlines()
    reading = None
    if op == 'read' and out:
        try:
            reading = json.loads(out[-1])['thermostat']
        except (ValueError, KeyError, TypeError):
            reading = None
    return p.returncode, reading


HELPER = pathlib.Path(__file__).resolve().parent / 't6-heat-target.py'
HOLD_C, RELEASE_C = 15, 21


def heat_target(c):
    p = subprocess.run([T6_PY, '-I', '-B', str(HELPER), str(c)], capture_output=True, text=True, timeout=60)
    try:
        r = json.loads(p.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        r = None
    return p.returncode, r


def note(**kw):
    with LOG.open('a') as f:
        f.write(json.dumps({'unix_ms': int(time.time() * 1000), 'local': time.strftime('%Y-%m-%d %H:%M:%S'), **kw}) + '\n')


def main():
    op = sys.argv[1] if len(sys.argv) > 1 else ''
    if op == 'hold':
        rc, r = t6('read')
        if rc != 0 or not r:
            note(op='hold', error='unreadable', exit=rc)
            return 3
        print('%s/%s' % (r.get('selected_mode'), r.get('target_c')), flush=True)
        rc2, r3 = heat_target(HOLD_C)
        ok = rc2 == 0 and bool(r3) and r3.get('selected_mode') == 1 and abs(float(r3.get('target_c')) - HOLD_C) < 0.3
        note(op='hold', found=[r.get('selected_mode'), r.get('target_c')], set_exit=rc2, read_back=r3, ok=ok)
        return 0 if ok else 4
    if op == 'release':
        rc, r2 = heat_target(RELEASE_C)
        ok = rc == 0 and bool(r2) and r2.get('selected_mode') == 1 and abs(float(r2.get('target_c')) - RELEASE_C) < 0.3
        note(op='release', set_exit=rc, read_back=r2, ok=ok)
        return 0 if ok else 4
    if op == 'check':
        rc, r = t6('read')
        note(op='check', exit=rc, mode=r and r.get('selected_mode'), target_c=r and r.get('target_c'))
        if rc != 0 or not r:
            return 2
        if r.get('selected_mode') != 1 or r.get('target_c') is None:
            return 2
        t = float(r['target_c'])
        return 0 if t <= HOLD_C + 0.5 else 1 if t >= RELEASE_C - 0.5 else 2
    return 2


if __name__ == '__main__':
    sys.exit(main())
