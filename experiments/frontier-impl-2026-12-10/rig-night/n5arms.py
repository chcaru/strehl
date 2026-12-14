"""Lane rig-night5, section 3 by the root's ruling (a): the arms of expose-long 9a as survey-kind runs at the listed
planes under one standing Heating hold (night 4's method). f/8, ISO 100, four shots a group, lamp on. Rungs are extra
four-shot groups at their planes, right after the plane's base group (the product's order). Every frame is kept;
each run is moved to caps\\night5 and named in captures.json with its arm.

    python n5arms.py ARM [ARM ...]       arms: A1 B1 C1 D1 C2 B2 A2 D3 A3 B3

For every group a row goes to <scratch>/groups-manifest.tsv: arm, tag, run folder, group index (0-based, in run
order), plane number (1-based, within the arm), focus position, exposure (s), base or rung. Also per run: the
thermostat (mode, set-point, furnace state) before and after, and the times. Stops (no new arm) once the standing hold
has under MIN_LEFT_S of its cap left, or C: is under 110 GB free.
"""
import json
import shutil
import sys
import time

import nl
from nl import fr, rigx

MIN_LEFT_S = 8 * 60
TSV = nl.SCR / 'groups-manifest.tsv'
SPAN0 = 62599


def plan(arm):
    kind = arm[0]
    if kind == 'A':
        planes = [SPAN0 + 9 * k for k in range(32)]
        return planes, 1.0, None, set()
    if kind == 'B':
        planes = [SPAN0 + 20 * k for k in range(15)]
        return planes, 3.2, None, set()
    if kind == 'C':
        planes = [SPAN0 + 23 * k for k in range(13)]
        return planes, 3.2, 0.4, set(range(1, 14, 2))
    if arm == 'D1':
        planes = [62669 + 20 * k for k in range(8)]
        return planes, 5.0, 1.6, set(range(1, 9))
    if arm == 'D3':
        planes = [62669 + 20 * k for k in range(8)]
        return planes, 5.0, 1.6, {1, 3, 5, 7}
    raise SystemExit('unknown arm ' + arm)


def stand_left():
    h = rigx.state()['holds']
    st = [a for a in h['active'] if a.get('standing') and a['state'] == 'held']
    if not st:
        return None
    return st[0]['until_unix_ms'] / 1000 - time.time()


nl.night.night_start()
if not TSV.exists():
    TSV.write_text('arm\ttag\tfolder\tgroup\tplane\tfocus\texposure_s\trole\n')
for arm in sys.argv[1:]:
    left = stand_left()
    free = shutil.disk_usage('C:/').free / 1e9
    if left is None or left < MIN_LEFT_S or free < 110:
        print(time.strftime('%H:%M:%S'), 'STOP before', arm, 'stand left', left, 'C: free %.0f GB' % free, flush=True)
        break
    planes, base, rung, rung_planes = plan(arm)
    positions, codes, rows = [], [], []
    cb = fr.code_for(base)
    cr = fr.code_for(rung) if rung else None
    for i, p in enumerate(planes, 1):
        positions.append(p); codes.append(cb); rows.append((i, p, base, 'base'))
        if rung and i in rung_planes:
            positions.append(p); codes.append(cr); rows.append((i, p, rung, 'rung'))
    tag = 'N5-' + arm
    th0 = nl.tread('before ' + tag)
    nl.beat('arm ' + arm)
    t1 = time.time()
    fr.run_positions(tag, positions, 800, 100, codes, 4,
                     'night5 %s: %d planes %d..%d, base %.1f s%s; survey-kind under the standing hold' % (
                         arm, len(planes), planes[0], planes[-1], base, (', rung %.1f s on planes %s' % (rung, sorted(rung_planes))) if rung else ''))
    t2 = time.time()
    fr.move(tag)
    nl.complete_rows(tag)
    row = [x for x in nl.capture_rows() if x['tag'] == tag][-1]
    th1 = nl.tread('after ' + tag)
    with TSV.open('a') as f:
        for g, (i, p, e, role) in enumerate(rows):
            f.write('%s\t%s\t%s\t%d\t%d\t%d\t%.1f\t%s\n' % (arm, tag, row['folder'], g, i, p, e, role))
    print(json.dumps(dict(arm=arm, folder=row['folder'], groups=len(positions), frames=row.get('frames_on_disk'),
                          gb=row.get('stored_gb'), start=time.strftime('%H:%M:%S', time.localtime(t1)),
                          end=time.strftime('%H:%M:%S', time.localtime(t2)),
                          thermostat_before=[th0['mode'], th0['target_c'], th0['state']],
                          thermostat_after=[th1['mode'], th1['target_c'], th1['state']], stand_left_s=round(stand_left() or -1))), flush=True)
