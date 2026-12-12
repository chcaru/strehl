"""Lane rig, night of 2026-12-10/11: a thin layer over the frontier round's drivers
(experiments/frontier-2026-12-10/rig: rigx, night, fr) and the day session's day.py.

Importing this module redirects every scratch path of those drivers to C:/strehl-scratch/impl/rig-night
(found.json, heater-found.json, the event log, night-start). Captures are kept, as each finishes, in
C:/strehl-scratch/impl/rig/caps with a row appended to captures.json there (rows already there are not
changed). Nothing here touches the rig on import.

The thermostat helpers here never print the pairing file, a key or an address: night.t6 runs the
owner's script, which prints only the readings.
"""
import json
import os
import pathlib
import sys
import threading
import time

HERE = pathlib.Path(__file__).resolve().parent
DRV = HERE.parent.parent / 'frontier-2026-12-10' / 'rig'
DAY = HERE.parent / 'rig'
sys.path.insert(0, str(DRV))
sys.path.insert(0, str(DAY))
import rigx  # noqa: E402
import night  # noqa: E402
import fr  # noqa: E402

SCR = pathlib.Path(os.environ.get('STREHL_RIG_SCR') or 'C:/strehl-scratch/impl/rig-night')  # session 2: rig-night2
SCR.mkdir(parents=True, exist_ok=True)
rigx.SCRATCH = SCR
rigx.LOG = SCR / 'series.jsonl'
night.SCR = SCR
night.FOUND = SCR / 'found.json'
night.CONNECTED = SCR / 'found-connected.json'
night.HEATER_FOUND = SCR / 'heater-found.json'
night.NIGHT_START = SCR / 'night-start.txt'
fr.SCR = SCR

import day  # noqa: E402  (sets fr.KEEP / fr.CAPS to the caps folder)

if os.environ.get('STREHL_RIG_KEEP'):           # lane rig-day2: C:/strehl-scratch/impl/rig/caps/day2
    day.KEEP = fr.KEEP = pathlib.Path(os.environ['STREHL_RIG_KEEP'])
    fr.KEEP.mkdir(parents=True, exist_ok=True)
    fr.CAPS = fr.KEEP / 'captures.json'
KEEP = day.KEEP
CAPS = fr.CAPS
HEARTBEAT = SCR / 'heartbeat.txt'
THERMO = SCR / 'thermostat.jsonl'
SWITCHES = SCR / 'switches.jsonl'
STOPFILE = SCR / 'STOP'

tlock = threading.Lock()


def now_ms():
    return int(time.time() * 1000)


def event(kind, **kw):
    """One switch or milestone, unix ms, to switches.jsonl (and the driver's log)."""
    rec = {'unix_ms': now_ms(), 'local': time.strftime('%Y-%m-%d %H:%M:%S'), 'event': kind, **kw}
    with SWITCHES.open('a') as f:
        f.write(json.dumps(rec) + '\n')
    rigx.note(rec)
    rigx.log('EVENT', kind, json.dumps(kw))
    return rec


_progress = [time.time()]
PROGRESS_WINDOW_S = 900


def beat(note=''):
    """The main thread's sign of progress; also touches the heartbeat at once."""
    _progress[0] = time.time()
    _write_beat(note)


def _write_beat(note):
    # atomic: a reader never sees an empty or half-written file (2026-12-11 11:26: a dead-man read one and fired).
    # One temporary file per thread (12:44: two threads of one process collided on one name), and a failed write
    # (the reader holding the file for a moment) is tried again and never ends the caller.
    tmp = HEARTBEAT.with_name('heartbeat.%d.%d.tmp' % (os.getpid(), threading.get_ident()))
    for _ in range(5):
        try:
            tmp.write_text('%d %s %s\n' % (now_ms(), os.getpid(), note))
            os.replace(tmp, HEARTBEAT)
            return
        except OSError:
            time.sleep(0.2)


class Heart:
    """Touches the heartbeat every 20 s while the main thread lives and has shown progress (beat) within
    PROGRESS_WINDOW_S: a hung driver lets the heartbeat go stale."""

    def __init__(self):
        self.stop = False
        beat('heart start')
        self.t = threading.Thread(target=self.run, daemon=True)
        self.t.start()

    def run(self):
        main = threading.main_thread()
        while not self.stop and main.is_alive():
            if time.time() - _progress[0] < PROGRESS_WINDOW_S:
                _write_beat('driver')
            time.sleep(20)


def tread(note=''):
    with tlock:
        rc, r = night.heater('read')
    rec = {'unix_ms': now_ms(), 'local': time.strftime('%H:%M:%S'), 'note': note, 'exit': rc,
           'state': r and r.get('equipment_state'), 'mode': r and r.get('selected_mode'),
           'target_c': r and r.get('target_c'), 'indoor_c': r and r.get('indoor_c')}
    with THERMO.open('a') as f:
        f.write(json.dumps(rec) + '\n')
    return rec


class ThermoLog:
    """Reads the thermostat every `every` s into thermostat.jsonl (calls serialised with switches)."""

    def __init__(self, every=20):
        self.every = every
        self.stop = False
        self.t = threading.Thread(target=self.run, daemon=True)
        self.t.start()

    def run(self):
        while not self.stop:
            t0 = time.time()
            try:
                tread()
            except Exception as e:  # noqa: BLE001
                with THERMO.open('a') as f:
                    f.write(json.dumps({'unix_ms': now_ms(), 'error': repr(e)}) + '\n')
            while not self.stop and time.time() - t0 < self.every:
                time.sleep(0.5)

    def end(self):
        self.stop = True
        self.t.join(timeout=60)


def heater_switch(to):
    """'off' holds the heater off; 'found' puts the mode found back. Verified by reading back; unix ms logged.
    The target is never written (the thermostat script has no target command)."""
    t_cmd = now_ms()
    with tlock:
        rc, r = night.heater('off' if to == 'off' else 'restore')
    f = json.loads(night.HEATER_FOUND.read_text())['found']
    want = 0 if to == 'off' else f['selected_mode']
    ok = rc == 0 and bool(r) and r.get('selected_mode') == want
    event('heater', to=to, command_unix_ms=t_cmd, exit=rc, mode=r and r.get('selected_mode'),
          equipment_state=r and r.get('equipment_state'), target_c=r and r.get('target_c'),
          indoor_c=r and r.get('indoor_c'), verified=ok)
    with THERMO.open('a') as fh:
        fh.write(json.dumps({'unix_ms': now_ms(), 'local': time.strftime('%H:%M:%S'), 'note': 'switch ' + to,
                             'exit': rc, 'mode': r and r.get('selected_mode'), 'state': r and r.get('equipment_state'),
                             'target_c': r and r.get('target_c'), 'indoor_c': r and r.get('indoor_c')}) + '\n')
    if not ok:
        raise RuntimeError('thermostat did not read back after switch %s' % to)
    return r


def capture_rows():
    j = json.loads(CAPS.read_text())
    return j['captures']


def complete_rows(tag):
    """Add id, frames on disk, stored size and start time to this session's rows of TAG (only rows that
    began tonight: rows already in captures.json are not touched)."""
    t0 = night.night_start()
    j = json.loads(CAPS.read_text())
    for r in j['captures']:
        if r.get('tag') != tag or (r.get('began_unix') or 0) < t0 - 60 or r.get('id'):
            continue
        folder = pathlib.Path(r['folder'])
        r['id'] = folder.name
        r['frames_on_disk'] = len(list(folder.glob('frame-*.straw')))
        r['stored_gb'] = round(sum(f.stat().st_size for f in folder.rglob('*') if f.is_file()) / 1e9, 3)
        r['start_local'] = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(r['began_unix']))
        r['session'] = 'rig-night 2026-12-10/11'
    CAPS.write_text(json.dumps(j, indent=1))


def d_free_gb():
    return night.free_gb()


def stop_requested():
    return STOPFILE.exists()
