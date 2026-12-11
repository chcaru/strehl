"""C of the day session: the frames "Measure this hold" needs (capture.md C8 step 6, C3's probe).

    python hold.py TAG POS PHASES PHASE_S CADENCE_S      e.g. hold.py C-hold 56500 off,on,off,on 300 30

At one focus position (f/8): C3's stillness probe, one four-shot group at 3.2 s ISO 100 then one at
0.4 s ISO 800 (T / 8 with the ISO raised eight times), started every CADENCE_S (or at once when a probe
overruns), for PHASE_S per phase. A phase `off` holds the heater off (night.heater off), `on` puts it back
as found (night.heater restore); the switch is made at the start of the phase. The thermostat is read
every 20 s by a logger thread (calls serialised) into C:/strehl-scratch/impl/rig/TAG-thermostat.jsonl.
Every probe's two runs are registered in captures.json (fr.register via day.run) with phase and index.
The heater is left in the state of the last phase; the caller restores it.
"""
import json
import pathlib
import sys
import threading
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import day  # noqa: E402  (patches fr's keep folder and captures.json)
import fr  # noqa: E402
import night  # noqa: E402
import rigx  # noqa: E402

tag, pos, phases, phase_s, cadence = sys.argv[1], int(sys.argv[2]), sys.argv[3].split(','), float(sys.argv[4]), float(sys.argv[5])
LOGF = pathlib.Path('C:/strehl-scratch/impl/rig/%s-thermostat.jsonl' % tag)
lock = threading.Lock()
stop = False


def tread(note=''):
    with lock:
        rc, r = night.heater('read')
    rec = {'unix_ms': int(time.time() * 1000), 'local': time.strftime('%H:%M:%S'), 'note': note, 'exit': rc,
           'state': r and r.get('equipment_state'), 'mode': r and r.get('selected_mode'), 'indoor_c': r and r.get('indoor_c')}
    with LOGF.open('a') as f:
        f.write(json.dumps(rec) + '\n')
    return rec


def logger():
    while not stop:
        try:
            tread()
        except Exception as e:  # noqa: BLE001
            with LOGF.open('a') as f:
                f.write(json.dumps({'unix_ms': int(time.time() * 1000), 'error': repr(e)}) + '\n')
        for _ in range(20):
            if stop:
                break
            time.sleep(1)


def switch(phase):
    with lock:
        rc, r = night.heater('off' if phase == 'off' else 'restore')
    with LOGF.open('a') as f:
        f.write(json.dumps({'unix_ms': int(time.time() * 1000), 'local': time.strftime('%H:%M:%S'), 'note': 'switch ' + phase,
                            'exit': rc, 'mode': r and r.get('selected_mode'), 'state': r and r.get('equipment_state')}) + '\n')
    if rc != 0 or not r or r.get('selected_mode') != (0 if phase == 'off' else 1):
        raise SystemExit('thermostat did not read back after switch %s: %s %s' % (phase, rc, r))


def main():
    global stop
    rigx.set_aperture(800)
    rigx.set_shots(4)
    long_c, short_c = fr.code_for(3.2), fr.code_for(0.4)
    t = threading.Thread(target=logger, daemon=True)
    t.start()
    try:
        for pi, phase in enumerate(phases):
            switch(phase)
            t_phase = time.time()
            k = 0
            while time.time() - t_phase < phase_s:
                due = t_phase + k * cadence
                while time.time() < due:
                    time.sleep(0.5)
                common = dict(phase=phase, phase_index=pi, probe=k, probe_due_s=round(due - t_phase, 1), read_heater=False)
                day.run(tag, [pos], 800, 100, [long_c], 4, 'C3 probe long: 3.2 s ISO 100 four-shot, heater %s' % phase,
                        arm='long', **common)
                day.run(tag, [pos], 800, 800, [short_c], 4, 'C3 probe short: 0.4 s ISO 800 four-shot, heater %s' % phase,
                        arm='short', **common)
                k += 1
                # next probe at the next cadence tick that has not passed
                k = max(k, int((time.time() - t_phase) // cadence) + (1 if (time.time() - t_phase) % cadence > 0.5 else 0))
                k = max(k, 1)
    finally:
        stop = True
        t.join(timeout=30)
        tread('end')


if __name__ == '__main__':
    main()
