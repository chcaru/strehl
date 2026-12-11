"""The owner's heating hold (desktop side of a `command` hold, `on: desktop`): heating off for a capture, back to
Heat at the end. Installed copy: %LOCALAPPDATA%\\Strehl\\hold-programs\\heating-hold.py, named by the owner's
%LOCALAPPDATA%\\Strehl\\holds.json.

    heating-hold.py hold       prints the mode found (the token, for the record), then sets the thermostat Off
    heating-hold.py release    sets the thermostat to Heat, whatever the token: the owner's rule is "back to Heat
                               at 21 C" (the target is never written; the thermostat keeps its own 21 C). Safe to
                               run when the hold was never applied or was already released: it only sets Heat.
    heating-hold.py check      exit 0 held (mode Off), 1 released (mode Heat), 2 unknown (unreadable, or another mode)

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
        print(str(r.get('selected_mode')), flush=True)
        rc2, _ = t6('off')
        rc3, r3 = t6('read')
        ok = rc2 == 0 and bool(r3) and r3.get('selected_mode') == 0
        note(op='hold', found=r.get('selected_mode'), set_exit=rc2, read_back=r3 and r3.get('selected_mode'), ok=ok)
        return 0 if ok else 4
    if op == 'release':
        rc, _ = t6('heat')
        rc2, r2 = t6('read')
        ok = rc == 0 and bool(r2) and r2.get('selected_mode') == 1
        note(op='release', set_exit=rc, read_back=r2 and r2.get('selected_mode'), target_c=r2 and r2.get('target_c'), ok=ok)
        return 0 if ok else 4
    if op == 'check':
        rc, r = t6('read')
        note(op='check', exit=rc, mode=r and r.get('selected_mode'))
        if rc != 0 or not r:
            return 2
        return {0: 0, 1: 1}.get(r.get('selected_mode'), 2)
    return 2


if __name__ == '__main__':
    sys.exit(main())
