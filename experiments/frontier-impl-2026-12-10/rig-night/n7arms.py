"""Lane rig, night 7: one survey-kind arm of the step pair under the standing Heating hold (night 5's method).

    python n7arms.py ARM START END STEP BASE_CODE RUNG_CODE EVERY

Planes START, START + STEP, ... up to the last at or under END; f/8, ISO 100, four shots a group, lamp on. With EVERY > 0
a highlight group (four shots at RUNG_CODE) follows the base group (BASE_CODE) on planes 1, 1 + EVERY, ... (the
product's order); EVERY 0 shoots none. Every frame is kept: the run is moved from D: to STREHL_RIG_KEEP and named in
captures.json; a row per group goes to <scratch>/groups-manifest.tsv (arm, tag, folder, group, plane, focus,
exposure code, base or highlight).

Refuses to start when the standing hold's cap would fall inside the arm (estimated at 4B + 6 s a base group and
4R + 6 s a highlight group, plus 3 minutes), or when C: would fall under 100 GB after the arm (52 MB a frame).
The heartbeat is fed by a watcher while the host's message keeps changing (at least every 300 s) or the move is
copying. One JSON line at the end: folder, groups, frames, GB, times, first exposure, thermostat before and after.
"""
import json
import pathlib
import shutil
import sys
import threading
import time

import nl
from nl import fr, night, rigx

TSV = nl.SCR / 'groups-manifest.tsv'
FRAME_GB = 0.052
FLOOR_GB = 100.0
LAMP_ON_FILE = nl.SCR / 'lamp-on.txt'


def seconds(code):
    return night.seconds(code)


class Watch:
    def __init__(self):
        self.stop = False
        self.moving = None
        self.t = threading.Thread(target=self.run, daemon=True)
        self.t.start()

    def run(self):
        last_msg, last_change, last_size = None, time.time(), -1
        while not self.stop:
            try:
                if self.moving is not None:
                    dst = self.moving
                    size = sum(f.stat().st_size for f in dst.rglob('*') if f.is_file()) if dst.exists() else 0
                    if size != last_size:
                        last_size, last_change = size, time.time()
                else:
                    s = rigx.state()
                    m = (s.get('message') or '') + str(s.get('sequence_id'))
                    if m != last_msg:
                        last_msg, last_change = m, time.time()
                if time.time() - last_change < 300:
                    nl.beat('n7arms watch')
            except Exception:  # noqa: BLE001 - a failed read is not progress
                pass
            time.sleep(15)


def stand_left():
    h = rigx.state()['holds']
    st = [a for a in h['active'] if a.get('standing') and a['state'] == 'held']
    if not st:
        return None
    return st[0]['until_unix_ms'] / 1000 - time.time()


def first_exposure(folder):
    ev = pathlib.Path(folder) / 'events.jsonl'
    if not ev.exists():
        return None
    for line in open(ev, encoding='utf-8'):
        e = json.loads(line)
        if e['event'] in ('capture_intent', 'exposure_intent'):
            return e['unix_ms'] / 1000
    return None


if __name__ == '__main__':
    arm, start, end, step, base, rung, every = (sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]),
                                                int(sys.argv[5]), int(sys.argv[6]), int(sys.argv[7]))
    night.night_start()
    nl.beat('n7arms ' + arm)
    planes = list(range(start, end + 1, step))
    positions, codes, rows = [], [], []
    for i, pos in enumerate(planes, 1):
        positions.append(pos); codes.append(base); rows.append((i, pos, base, 'base'))
        if every > 0 and (i - 1) % every == 0:
            positions.append(pos); codes.append(rung); rows.append((i, pos, rung, 'highlight'))
    est_s = sum(4 * seconds(c) + 6 for c in codes)
    frames = 4 * len(positions)
    left = stand_left()
    free = shutil.disk_usage('C:/').free / 1e9
    plan = dict(arm=arm, planes=len(planes), first=planes[0], last=planes[-1], step=step, groups=len(positions),
                highlight_groups=len(positions) - len(planes), frames=frames, est_min=round(est_s / 60, 1),
                stand_left_min=None if left is None else round(left / 60, 1), c_free_gb=round(free, 1),
                c_after_gb=round(free - frames * FRAME_GB, 1))
    print(json.dumps(dict(step_='plan', **plan)), flush=True)
    if left is None or left < est_s + 180:
        print(json.dumps(dict(step_='refused', why='the stand would reach its cap inside the arm', **plan)), flush=True)
        sys.exit(3)
    if free - frames * FRAME_GB < FLOOR_GB:
        print(json.dumps(dict(step_='refused', why='C: would fall under 100 GB', **plan)), flush=True)
        sys.exit(4)
    if not TSV.exists():
        TSV.write_text('arm\ttag\tfolder\tgroup\tplane\tfocus\texposure_code\trole\n')
    w = Watch()
    tag = 'N7-' + arm
    th0 = nl.tread('before ' + tag)
    t1 = time.time()
    fr.run_positions(tag, positions, 800, 100, codes, 4,
                     'night7 %s: %d planes %d..%d step %d, base code %d, highlight code %d every %d; survey under the stand'
                     % (arm, len(planes), planes[0], planes[-1], step, base, rung, every))
    t2 = time.time()
    th1 = nl.tread('after ' + tag)
    row = [x for x in nl.capture_rows() if x['tag'] == tag][-1]
    src = pathlib.Path(row['folder'])
    t_first = first_exposure(src)
    nl.beat('move ' + tag)
    w.moving = nl.KEEP / src.name
    fr.move(tag)
    w.moving = None
    nl.complete_rows(tag)
    row = [x for x in nl.capture_rows() if x['tag'] == tag][-1]
    t3 = time.time()
    w.stop = True
    with TSV.open('a') as f:
        for g, (i, pos, c, role) in enumerate(rows):
            f.write('%s\t%s\t%s\t%d\t%d\t%d\t%d\t%s\n' % (arm, tag, row['folder'], g, i, pos, c, role))
    lamp_on = float(LAMP_ON_FILE.read_text()) if LAMP_ON_FILE.exists() else None
    print(json.dumps(dict(step_='done', arm=arm, folder=row['folder'], groups=len(positions), frames=row.get('frames_on_disk'),
                          gb=row.get('stored_gb'), start=time.strftime('%H:%M:%S', time.localtime(t1)),
                          end=time.strftime('%H:%M:%S', time.localtime(t2)), moved=time.strftime('%H:%M:%S', time.localtime(t3)),
                          first_exposure=None if t_first is None else time.strftime('%H:%M:%S', time.localtime(t_first)),
                          lamp_on_to_first_min=None if (t_first is None or lamp_on is None) else round((t_first - lamp_on) / 60, 1),
                          thermostat_before=[th0['mode'], th0['target_c'], th0['state'], th0['indoor_c']],
                          thermostat_after=[th1['mode'], th1['target_c'], th1['state'], th1['indoor_c']],
                          stand_left_min=round((stand_left() or -60) / 60, 1))), flush=True)
