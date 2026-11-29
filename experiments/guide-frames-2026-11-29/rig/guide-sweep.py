"""A guide sweep on the rig: single f/22 frames at several focus positions, taken as a
survey-kind run (several positions, never listed or followed as a stack), the camera's shot
count, aperture and exposure put back afterwards whatever happened.

  python guide-sweep.py DEST WHEN P1 P2 ...

DEST is a stack folder (the frames go to DEST/guide/) or any folder. WHEN labels the sweep
("before", "after"). The RAWs are moved out of the survey run's folder into DEST/guide/ as
WHEN-POSITION.ARW[.straw] and DEST/guide/guide.json lists them (appended across sweeps).
Exposure: f/22 at ISO 200 and 20 s, the same exposure as f/5.6 ISO 100 2.5 s.
"""
import json
import pathlib
import shutil
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / 'outputs/shelly-power-2026-11-18'))
import bench  # noqa: E402

F22, ISO, SHUTTER = 2200, 200, 13107210  # 200/10 s


def settled(timeout=150):
    return bench.wait(lambda s: s['editable'] and not s['busy'] and not s.get('command_pending'), timeout)


def set_and_check(op, check, timeout=60, **p):
    s = settled()
    bench.cmd(op, from_state=s, **p)
    return bench.wait(lambda a: not a['busy'] and a['editable'] and check(a), timeout)


def main(dest, when, positions):
    dest = pathlib.Path(dest)
    s = settled()
    e = s['exposure']
    restore = {'iso': e['iso'], 'shutter': e['shutter'], 'f': e['f_number'], 'shots': s['shots_per_plane']}
    print('restore', restore, flush=True)
    folder = None
    t0 = time.time()
    try:
        if restore['shots'] != 1:
            set_and_check('pixel_shift', lambda a: a['shots_per_plane'] == 1, shots=1)
        set_and_check('aperture', lambda a: a['exposure']['f_number'] == F22, f_number=F22)
        set_and_check('exposure', lambda a: a['exposure']['shutter'] == SHUTTER and a['exposure']['iso'] == ISO,
                      iso=ISO, shutter=SHUTTER)
        s = settled()
        seq = s['sequence_id'] + 1
        bench.cmd('capture_positions', positions=positions, keep_power_on=True, kind='survey', from_state=s)
        s = bench.wait(lambda a: a['sequence_id'] == seq and a['phase'] in ('complete', 'stopped', 'fault')
                       and not a['busy'], 120 + 60 * len(positions))
        assert s['phase'] == 'complete', (s['phase'], s.get('message'))
        bench.wait(lambda a: (a['storage'] or {}).get('pending_frames', 0) == 0, 300)
        rec = (bench.state()['storage'] or {}).get('receipt') or {}
        folder = pathlib.Path(rec['path'].replace(chr(92) * 2 + '?' + chr(92), '')).parent
    finally:
        # Back in reverse: shutter and ISO, aperture, shots.
        set_and_check('exposure', lambda a: a['exposure']['shutter'] == restore['shutter']
                      and a['exposure']['iso'] == restore['iso'], iso=restore['iso'], shutter=restore['shutter'])
        set_and_check('aperture', lambda a: a['exposure']['f_number'] == restore['f'], f_number=restore['f'])
        if restore['shots'] != 1:
            set_and_check('pixel_shift', lambda a: a['shots_per_plane'] == restore['shots'], shots=restore['shots'])
        s = settled()
        print('camera back:', s['exposure']['iso'], s['exposure']['shutter'], s['exposure']['f_number'],
              s['shots_per_plane'], flush=True)
    collect(folder, dest, when, positions)
    print('sweep', when, 'in', round(time.time() - t0, 1), 's', flush=True)


def collect(folder, dest, when, positions, first=1):
    """Moves a survey run's frames into DEST/guide/ (from frame number FIRST, for a resumed
    collect) and deletes the run's folder."""
    # A survey is never retaken: one file per position, in capture order.
    files = sorted(p for p in folder.iterdir() if p.name.startswith('frame-'))
    positions = positions[first - 1:]
    assert len(files) == len(positions), (len(files), len(positions), folder)
    guide = dest / 'guide'
    guide.mkdir(parents=True, exist_ok=True)
    index_path = guide / 'guide.json'
    index = json.loads(index_path.read_text()) if index_path.exists() else {
        'schema': 'strehl-guide-v1',
        'what': 'Guide frames: single stopped-down RAWs of the same staging, for alignment anchors (N3) '
                'and coarse-band truth (N4). Positions are the lens focus units of the stack.',
        'frames': []}
    for src, pos in zip(files, positions):
        suffix = src.name[src.name.index('.'):]  # .ARW or .ARW.straw
        target = guide / f'{when}-{pos}{suffix}'
        saved_ms = int(src.stat().st_mtime * 1000)
        shutil.move(str(src), target)
        index['frames'].append({'file': target.name, 'position': pos, 'when': when, 'f_number': F22 / 100,
                                'iso': ISO, 'shutter_s': 20.0, 'source': src.name, 'saved_unix_ms': saved_ms})
    index_path.write_text(json.dumps(index, indent=1) + '\n')
    for extra in ('events.jsonl', 'manifest.json', 'transfer-receipts.jsonl'):
        if (folder / extra).exists():
            shutil.copy(folder / extra, guide / f'{when}-{extra}')
    shutil.rmtree(folder)
    print('collected', when, len(files), 'frames ->', guide, flush=True)


if sys.argv[1] == 'collect':
    # collect RUN_FOLDER DEST WHEN FIRST P1 P2 ...
    collect(pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3]), sys.argv[4],
            [int(x) for x in sys.argv[6:]], int(sys.argv[5]))
else:
    main(sys.argv[1], sys.argv[2], [int(x) for x in sys.argv[3:]])
