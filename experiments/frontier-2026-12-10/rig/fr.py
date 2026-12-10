"""Frontier research rig night, 2026-12-10 (root). The new green scarab, owner's framing (focus near 23055).

  python fr.py survey LO HI STEP ISO SHUTTER_S [LABEL]   single-shot focus sweep + focus.py map
  python fr.py shot POS ISO SHUTTER_S [F]                one single RAW (exposure look); prints the folder
  python fr.py repeat TAG POS F ISO N T1 [T2 ...]         four-shot groups at one position: N rounds of the
                                                         listed shutters (seconds; nearest camera value)
  python fr.py singles TAG POS F ISO N T1 [T2 ...]        the same with single RAWs
  python fr.py dense TAG START END STEP F ISO T           four-shot groups at every position START..END
                                                         (capture_positions, kind survey, no ladder)
  python fr.py dark TAG POS F ISO N T1 [T2 ...]           lamp off, single RAWs, then lamp on again
  python fr.py dark4 TAG POS F ISO N T1 [T2 ...]          lamp off, four-shot groups
  python fr.py product START END STEP F T_S              plan-kind stack with the ladder (night.m1)
  python fr.py move TAG                                   move a finished capture from D: to C: scratch
  python fr.py state | heater off|restore|read | restore | safe | lock | unlock

Every finished run is appended to C:/strehl-scratch/frontier/rig/captures.json (the lanes read it).
"""
import json
import pathlib
import shutil
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import night  # noqa: E402
import rigx  # noqa: E402
from rigx import log, note, settled, state  # noqa: E402

SCR = rigx.SCRATCH
CAPS = SCR / 'captures.json'
KEEP = pathlib.Path('C:/strehl-scratch/frontier/caps')


def register(tag, rec, what, **extra):
    j = json.loads(CAPS.read_text()) if CAPS.exists() else {'captures': []}
    row = {'tag': tag, 'what': what, 'folder': rec['folder'], 'positions': rec.get('positions'),
           'shutters_s': [night.seconds(c) for c in (rec.get('shutters') or [])], 'shots': rec.get('shots'),
           'f_number': rec['state'].get('f'), 'iso': rec['state'].get('iso'), 'began_unix': rec.get('began_unix'),
           'wall_seconds': rec.get('wall_seconds'), 'local': time.strftime('%Y-%m-%d %H:%M:%S'), **extra}
    j['captures'].append(row)
    CAPS.write_text(json.dumps(j, indent=1))
    return row


def code_for(t):
    opts = state()['exposure']['shutter_options']
    return night.nearest(opts, t)


def run_positions(tag, positions, f, iso, codes, shots, what, kind='survey', lamp=True, **extra):
    rigx.set_light(lamp)
    if not lamp:
        time.sleep(5)
    rigx.set_aperture(f)
    rigx.set_exposure(iso, codes[0])
    rigx.set_shots(shots)
    settled()
    rec, s = rigx.positions_run(positions, kind=kind, shutters=codes, timeout=3 * 3600)
    rec.update({'event': 'frontier', 'tag': tag, 'what': what})
    note(rec)
    row = register(tag, rec, what, **extra)
    log(tag, 'done', rec['folder'], '%.0f s' % rec['wall_seconds'], 'D: free %.1f GB' % night.free_gb())
    return row


def survey(lo, hi, step, iso, t, label='survey'):
    code = code_for(t)
    positions = [night.clamp(v) for v in range(lo, hi + 1, step)]
    f = state()['exposure']['f_number']
    row = run_positions(label, positions, f, iso, [code] * len(positions), 1, 'single-shot focus sweep')
    j = night.focus_map(row['folder'], SCR / label)
    return row, j


def repeat(tag, pos, f, iso, n, times, shots=4, lamp=True, what=None):
    codes = [code_for(t) for t in times] * n
    return run_positions(tag, [pos] * len(codes), f, iso, codes, shots,
                         what or ('%d rounds of %s s at one position, %d-shot' % (n, times, shots)), lamp=lamp)


def dense(tag, start, end, step, f, iso, t):
    code = code_for(t)
    sgn = 1 if end >= start else -1
    positions = list(range(start, end + sgn, sgn * abs(step)))
    return run_positions(tag, positions, f, iso, [code] * len(positions), 4,
                         'four-shot through-focus stack, step %d, no ladder' % step, step=step)


def move(tag):
    j = json.loads(CAPS.read_text())
    for row in j['captures']:
        if row['tag'] != tag or row.get('moved'):
            continue
        src = pathlib.Path(row['folder'])
        assert src.parent.resolve() == rigx.CAPTURES.resolve(), src
        man = json.loads((src / 'manifest.json').read_text())
        assert man['started_unix_ms'] / 1000 >= night.night_start() - 60, 'not tonight\'s capture'
        KEEP.mkdir(parents=True, exist_ok=True)
        dst = KEEP / src.name
        shutil.move(str(src), str(dst))
        row['folder'] = str(dst)
        row['moved'] = True
        log('moved', src, '->', dst)
    CAPS.write_text(json.dumps(j, indent=1))


if __name__ == '__main__':
    op = sys.argv[1]
    a = sys.argv[2:]
    night.night_start()
    if op == 'survey':
        survey(int(a[0]), int(a[1]), int(a[2]), int(a[3]), float(a[4]), a[5] if len(a) > 5 else 'survey')
    elif op == 'shot':
        f = int(a[3]) if len(a) > 3 else state()['exposure']['f_number']
        row = run_positions('shot', [int(a[0])], f, int(a[1]), [code_for(float(a[2]))], 1, 'one single RAW')
        print(row['folder'])
    elif op == 'repeat':
        repeat(a[0], int(a[1]), int(a[2]), int(a[3]), int(a[4]), [float(v) for v in a[5:]])
    elif op == 'singles':
        repeat(a[0], int(a[1]), int(a[2]), int(a[3]), int(a[4]), [float(v) for v in a[5:]], shots=1)
    elif op == 'dense':
        dense(a[0], int(a[1]), int(a[2]), int(a[3]), int(a[4]), int(a[5]), float(a[6]))
    elif op == 'dark':
        repeat(a[0], int(a[1]), int(a[2]), int(a[3]), int(a[4]), [float(v) for v in a[5:]], shots=1, lamp=False,
               what='lamp off, single RAWs')
        rigx.set_light(True)
    elif op == 'dark4':
        repeat(a[0], int(a[1]), int(a[2]), int(a[3]), int(a[4]), [float(v) for v in a[5:]], shots=4, lamp=False,
               what='lamp off, four-shot groups')
        rigx.set_light(True)
    elif op == 'product':
        # product START END STEP F T_S: a plan-kind stack through the product path with the ladder (night.m1)
        start, end, step, f, t = int(a[0]), int(a[1]), int(a[2]), int(a[3]), float(a[4])
        night.m1(start, end, step, f, t)
        last = [json.loads(line) for line in open(rigx.LOG) if '"m1-end"' in line][-1]
        s = state()
        rec = {'folder': last['folder'], 'positions': [start, end, step], 'shutters': None, 'shots': 4,
               'began_unix': last['began_unix'], 'wall_seconds': last['wall_seconds'], 'state': rigx.brief(s)}
        register('product', rec, 'plan-kind stack through the product path, ladder as configured', step=step,
                 base_shutter_s=t, highlight=s['plan'].get('highlight'))
        log('product registered', last['folder'], last['phase'] if 'phase' in last else '')
    elif op == 'move':
        move(a[0])
    elif op == 'state':
        print(json.dumps(rigx.brief(state()), indent=1))
    elif op == 'heater':
        night.heater(a[0])
    elif op == 'restore':
        night.restore()
    elif op == 'safe':
        night.safe()
    elif op == 'lock':
        night.lock()
    elif op == 'unlock':
        night.unlock()
    else:
        raise SystemExit(__doc__)
