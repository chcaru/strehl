"""The heating hold for the desktop (`on: desktop` command hold), lane rig session 2.

    python heating_hold.py hold            prints the mode found (the token), then sets the thermostat Off
    python heating_hold.py release [TOKEN] puts the token's mode back (Heat when the token is empty)
    python heating_hold.py check           exit 0 held (Off), 1 released, 2 unknown

Runs the owner's thermostat script (it prints only readings; the pairing file is never read here). Each call
appends one line to heating-hold.log beside this desktop's settings (argument 2 of the environment
STREHL_RIG_HOLD_LOG, else the folder of this script). It never writes the target: the script has no target
command. Mode numbers: 0 off, 1 heat, 2 cool.
"""
import json
import os
import pathlib
import subprocess
import sys
import time

T6_DIR = r'C:\Users\chris\Documents\Codex\2026-11-25\ar\work'
T6_PY = T6_DIR + r'\homekit-venv\Scripts\python.exe'
NAMES = {0: 'off', 1: 'heat', 2: 'cool'}
LOG = pathlib.Path(os.environ.get('STREHL_RIG_HOLD_LOG') or (pathlib.Path(__file__).resolve().parent / 'heating-hold.log'))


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
    op = sys.argv[1]
    if op == 'hold':
        rc, r = t6('read')
        if rc != 0 or not r:
            note(op='hold', error='unreadable', exit=rc)
            return 3
        found = r.get('selected_mode')
        print(str(found), flush=True)          # the token: the mode found
        rc2, _ = t6('off')
        rc3, r3 = t6('read')
        ok = rc2 == 0 and r3 and r3.get('selected_mode') == 0
        note(op='hold', found=found, target_c=r.get('target_c'), set_exit=rc2, read_back=r3 and r3.get('selected_mode'),
             equipment_state=r3 and r3.get('equipment_state'), ok=bool(ok))
        return 0 if ok else 4
    if op == 'release':
        token = (sys.argv[2] if len(sys.argv) > 2 else '') or os.environ.get('STREHL_HOLD_TOKEN', '')
        try:
            mode = int(token.strip())
        except ValueError:
            mode = 1                             # empty or unreadable token: the safe default here is Heat
        mode = mode if mode in NAMES else 1
        rc, _ = t6(NAMES[mode])
        rc2, r2 = t6('read')
        ok = rc == 0 and r2 and r2.get('selected_mode') == mode
        note(op='release', token=token, set=NAMES[mode], set_exit=rc, read_back=r2 and r2.get('selected_mode'),
             target_c=r2 and r2.get('target_c'), equipment_state=r2 and r2.get('equipment_state'), ok=bool(ok))
        return 0 if ok else 4
    if op == 'check':
        rc, r = t6('read')
        token = os.environ.get('STREHL_HOLD_TOKEN', '').strip()
        note(op='check', exit=rc, mode=r and r.get('selected_mode'), token=token)
        if rc != 0 or not r:
            return 2
        if token == '0':
            # the heater was found off: holding changed nothing, so Off cannot tell held from released
            # (2026-12-11 14:09: reading Off as "held" made the host retry a release that had succeeded)
            return 1 if r.get('selected_mode') == 0 else 2
        return 0 if r.get('selected_mode') == 0 else 1
    return 2


if __name__ == '__main__':
    sys.exit(main())
