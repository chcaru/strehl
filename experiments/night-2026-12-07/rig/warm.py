"""Does a camera that is only switched on warm (and walk) like one that is taking pictures? (5.3)

  python warm.py arm LABEL MODE [MINUTES=40] [CADENCE_S=180]      MODE is idle or capturing
  python warm.py off                                                camera and lamp off (logged)

One arm starts from a cold camera (plug off for at least 30 minutes; the host's camera.on_for_s
reads the plug's age once it is on). It switches the camera and the lamp on, connects, and from then
on takes a PROBE every CADENCE_S seconds at one fixed focus position P0 (the butterfly's reference
focus, 22642), approached from below like every run:

  probe  = one survey run, single shots, positions [P0, P0], shutters [4 s, 0.5 s]: the 4 s frame is
           the thermometer (hot photosites on the unlit ground), the 0.5 s frame (the stack's base
           exposure, f/5.6, ISO 100) is registered against the arm's first one for walk and scale.
           The base frame is taken last so the camera is left at the base shutter.
  sweep  = one survey run, single shots at P0-40 ... P0+40 in steps of 5 (17 frames), base
           exposure: a through-focus curve per tile, for the focus creep. At the start, the middle
           and the end of the arm.

MODE idle: nothing else. The host stays connected and, idle, pulls a live-view frame about every
120 ms (worker.rs) -- that is the product's "camera on, waiting" state. The preview generation
counter is logged to show it.
MODE capturing: between probes the camera works as in a stack: four-shot groups, base exposure,
ascending focus ladders P0-60 ... in steps of 6 (one survey run per gap, sized to end before the
next probe); each ladder's folder is deleted as soon as its frames are on the PC (they are not
measured; only the probes and sweeps are kept).

Managed power is switched off for the arm (the host would otherwise power the camera down after a
run) and is put back by `restore-power`. A separate poller (poll.py) records the plugs' watts every
few seconds. Everything goes to C:/strehl-scratch/night/rig/series.jsonl.
"""
import json
import sys
import time

import rigx
from rigx import cmd, log, note, settled, state, wait

P0 = 22642
BASE = 327690        # 0.5 s
LONG = 2621450       # 4 s
ISO = 100
F = 560
SWEEP = list(range(P0 - 40, P0 + 41, 5))


def camera_up():
    s = state()
    note({'event': 'arm-before', **rigx.brief(s)})
    t_on = time.time()
    if not (s['power']['camera'] or {}).get('on'):
        cmd('power', device='camera', on=True)
        note({'event': 'camera', 'on': True})
    else:
        log('camera already on: NOT a cold start', rigx.power(s))
        note({'event': 'camera-already-on', **rigx.power(s)})
    time.sleep(2)
    s = wait(lambda a: not a['busy'], 180)  # wake_camera powers, waits and connects in one command
    rigx.set_light(True)
    s = wait(lambda a: not a['busy'], 60)
    if not s['connected']:
        cmd('connect')
        s = wait(lambda a: a['connected'] and not a['busy'], 180)
    s = settled()
    note({'event': 'connected', 'seconds_after_on': round(time.time() - t_on, 1), **rigx.brief(s)})
    if s['power']['manage_stack']:  # the host takes this only with a camera connected
        cmd('power_plan', enabled=False)
        s = wait(lambda a: not a['busy'] and not a['power']['manage_stack'], 60)
        note({'event': 'manage-power', 'enabled': False})
    rigx.set_aperture(F)
    rigx.set_exposure(ISO, BASE)
    return t_on


def probe(label, t_on, k):
    rigx.set_shots(1)
    rec, s = rigx.positions_run([P0, P0], shutters=[LONG, BASE])
    rec.update({'event': 'probe', 'label': label, 'k': k, 'minutes_on': round((rec['began_unix'] - t_on) / 60, 3)})
    note(rec)
    log('probe', k, '%.1f min' % rec['minutes_on'], rec['folder'], rigx.power(s))
    return rec


def sweep(label, t_on, k):
    rigx.set_shots(1)
    rigx.set_exposure(ISO, BASE)
    rec, s = rigx.positions_run(SWEEP)
    rec.update({'event': 'sweep', 'label': label, 'k': k, 'minutes_on': round((rec['began_unix'] - t_on) / 60, 3)})
    note(rec)
    log('sweep', k, '%.1f min' % rec['minutes_on'], rec['folder'], '%.0f s' % rec['wall_seconds'])
    return rec


def work_until(deadline, label, created_after, per_group):
    """Four-shot ladders until the deadline; returns the measured seconds per group."""
    rigx.set_shots(4)
    while True:
        left = deadline - time.time()
        n = int((left - 12) / per_group)
        if n < 3:
            return per_group
        n = min(n, 40)
        positions = [P0 - 60 + 6 * i for i in range(n)]
        rec, s = rigx.positions_run(positions)
        per_group = 0.5 * per_group + 0.5 * (rec['wall_seconds'] / n)
        size = rigx.delete_capture(rec['folder'], created_after)
        note({'event': 'work', 'label': label, 'groups': n, 'wall_seconds': rec['wall_seconds'],
              'began_unix': rec['began_unix'], 'bytes_deleted': size, 'power': rigx.power(s)})
        log('work', n, 'groups', '%.0f s' % rec['wall_seconds'], '%.1f s/group' % per_group)


def arm(label, mode, minutes=40.0, cadence=180.0):
    assert mode in ('idle', 'capturing')
    created_after = time.time() - 5
    t_on = camera_up()
    note({'event': 'arm-start', 'label': label, 'mode': mode, 't_on_unix': t_on, 'minutes': minutes, 'cadence_s': cadence,
          'p0': P0, 'sweep': SWEEP, 'base_shutter': BASE, 'long_shutter': LONG})
    end = t_on + minutes * 60
    sweeps_at = [0.0, minutes / 2, minutes - 1.5]  # minutes after switch-on, taken right after the probe due then
    k = 0
    per_group = 8.0
    done_sweeps = set()
    try:
        while True:
            due = t_on + 60 + k * cadence  # first probe a minute after switch-on
            if due > end:
                break
            if mode == 'capturing' and time.time() < due - 20:
                per_group = work_until(due - 2, label, created_after, per_group)
            while time.time() < due:
                time.sleep(min(5, max(0.1, due - time.time())))
            probe(label, t_on, k)
            for j, m in enumerate(sweeps_at):
                if j not in done_sweeps and (time.time() - t_on) / 60 >= m:
                    sweep(label, t_on, j)
                    done_sweeps.add(j)
            k += 1
        for j in range(len(sweeps_at)):
            if j not in done_sweeps:
                sweep(label, t_on, j)
    finally:
        s = state()
        note({'event': 'arm-end', 'label': label, 'mode': mode, 'probes': k, **rigx.brief(s)})
        log('arm', label, 'ended with', k, 'probes')


def off():
    s = settled()
    rigx.set_shots(4)
    rigx.set_exposure(ISO, BASE)
    rigx.set_light(False)
    s = state()
    if (s['power']['camera'] or {}).get('on'):
        cmd('power', device='camera', on=False)
        s = wait(lambda a: not a['busy'] and not (a['power']['camera'] or {}).get('on'), 180)
    note({'event': 'camera', 'on': False, **rigx.brief(s)})
    log('camera and lamp off', rigx.power(s))


if __name__ == '__main__':
    what = sys.argv[1]
    if what == 'arm':
        arm(sys.argv[2], sys.argv[3], float(sys.argv[4]) if len(sys.argv) > 4 else 40.0,
            float(sys.argv[5]) if len(sys.argv) > 5 else 180.0)
    elif what == 'off':
        off()
    elif what == 'state':
        print(json.dumps(rigx.brief(state()), indent=1))
