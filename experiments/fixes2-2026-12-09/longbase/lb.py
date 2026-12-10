"""Fix round 2, evening (owner: "you can probably run the rig test now ... maybe do a few samples"):
why a 1.6 s base disagrees with its 0.4 s group at the hand-over (overexpose.md: planes 1, 4, 6, 8 read
1.032-1.039, plane 7 0.931, limit 1 +- 0.03).

Single RAWs at one focus position, exposures alternating, through the product path (capture_positions,
kind survey). Arms (state the hypothesis each separates):
  A8   ISO 800,  [1.6 s, 0.4 s] x 4 at plane 8 (62735)  the failing condition
  A7   ISO 800,  [1.6 s, 0.4 s] x 4 at plane 7 (62720)  the failing condition, the other sign
  E8   ISO 3200, [0.4 s, 0.1 s] x 4 at plane 8          E1's passing condition, same DN levels, 4x shorter
  S8   ISO 800,  [0.4 s, 0.1 s] x 3 at plane 8          same ISO as A, 4x shorter, 4x darker
  D8   ISO 800,  [1.6 s, 0.4 s] x 2 at plane 8, lamp off (dark offset / ambient)

  python lb.py found | up | run | restore | safe
Records: C:/strehl-scratch/sw/rig3/lb.json (folders per arm); rig events in rig3/series.jsonl.
"""
import json
import pathlib
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import night  # noqa: E402
import rigx  # noqa: E402
from rigx import idle, log, note, settled, state  # noqa: E402

SCR = rigx.SCRATCH
REC = SCR / 'lb.json'
T16, T04 = 1048586, 262154  # the overexposed capture's codes: 1.6 s, 0.4 s
P8, P7 = 62735, 62720
F = 800


def found():
    s = idle()
    if night.FOUND.exists():
        log('found.json exists; not overwritten')
    else:
        night.FOUND.write_text(json.dumps(s, indent=1))
        note({'event': 'found', **rigx.brief(s)})
    print(json.dumps(rigx.brief(s), indent=1))


def arms(opts):
    t01 = night.nearest(opts, 0.1)
    return [
        ('A8', 800, P8, [T16, T04] * 4, True),
        ('A7', 800, P7, [T16, T04] * 4, True),
        ('E8', 3200, P8, [T04, t01] * 4, True),
        ('S8', 800, P8, [T04, t01] * 3, True),
        ('D8', 800, P8, [T16, T04] * 2, False),
    ]


def run():
    rec = json.loads(REC.read_text()) if REC.exists() else {'arms': {}}
    s = rigx.set_aperture(F)
    opts = s['exposure']['shutter_options']
    for c in (T16, T04):
        assert c in opts, ('shutter code not offered', c)
    rigx.set_shots(1)
    for tag, iso, pos, codes, lamp in arms(opts):
        if tag in rec['arms']:
            continue
        rigx.set_light(lamp)
        if not lamp:
            time.sleep(5)
        rigx.set_exposure(iso, codes[0])
        settled()
        r, s = rigx.positions_run([pos] * len(codes), kind='survey', shutters=codes, timeout=1800)
        r.update({'event': 'lb', 'tag': tag, 'iso': iso, 'position': pos, 'lamp': lamp, 'codes': codes,
                  'seconds': [night.seconds(c) for c in codes]})
        note(r)
        rec['arms'][tag] = r
        REC.write_text(json.dumps(rec, indent=1))
        log(tag, 'done', r['folder'], '%.0f s' % r['wall_seconds'])
    rigx.set_light(True)


if __name__ == '__main__':
    op = sys.argv[1]
    night.night_start()
    {'found': found, 'up': night.camera_up, 'run': run, 'restore': night.restore, 'safe': night.safe,
     'lock': night.lock, 'unlock': night.unlock,
     'state': lambda: print(json.dumps(rigx.brief(state()), indent=1))}[op]()
