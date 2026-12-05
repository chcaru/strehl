"""Twin planes: the same focus positions photographed again and again over time.

  python twins.py pass LABEL [SHOTS]     one ascending pass over POSITIONS (single RAWs by default)
  python twins.py at LABEL POSITION N [SHOTS]   N exposures at one position (a burst)

A monotonic focus sweep confounds time with focus position: every plane is taken once, later
planes later. Repeating a few positions at several times separates what depends on the lens
position (magnification, the lens's own decentre) from what depends on time (thermal walk,
settling of the specimen, the lamp). Each pass is a `capture_positions` run of kind `survey`
(never followed, stacked or listed); the first position of a run is approached from below.
Folders and times are appended to C:/strehl-scratch/opps-2026-12-05/rig/series.jsonl.
"""
import json
import sys
import time

import rig
from rig import bench, note, settled

POSITIONS = list(range(19500, 20730, 135))  # ten planes across the 2026-12-02 scarab range


def run(label, positions, shots=1, kind='survey', shutters=None):
    s = settled()
    if s['shots_per_plane'] != shots:
        bench.cmd('pixel_shift', shots=shots)
        s = settled()
    expected = s['sequence_id'] + 1
    began = time.time()
    extra = {'shutters': shutters} if shutters else {}
    bench.cmd('capture_positions', positions=positions, keep_power_on=True, kind=kind, **extra)
    s = bench.wait(lambda a: a['sequence_id'] == expected and a['phase'] in ('complete', 'fault', 'stopped')
                   and not a['busy'], 1800)
    assert s['phase'] == 'complete', s['message']
    bench.wait(lambda a: (a['storage'] or {}).get('pending_frames', 0) == 0, 600)
    s = bench.state()
    path = s['storage']['receipt']['path']
    folder = path.replace(chr(92) * 2 + '?' + chr(92), '').rsplit(chr(92), 1)[0]
    rec = {'label': label, 'folder': folder, 'positions': positions, 'shots': shots, 'began_unix': began,
           'wall_seconds': time.time() - began, 'state': rig.brief(s)}
    if shutters:
        rec['shutters'] = shutters
    note(rec)
    print(json.dumps(rec), flush=True)
    return rec


if __name__ == '__main__':
    what = sys.argv[1]
    if what == 'pass':
        run(sys.argv[2], POSITIONS, int(sys.argv[3]) if len(sys.argv) > 3 else 1)
    elif what == 'at':
        run(sys.argv[2], [int(sys.argv[3])] * int(sys.argv[4]), int(sys.argv[5]) if len(sys.argv) > 5 else 1)
