"""Put back the controller state the 2026-12-08 restart dropped (pi-deploy lane).

  python restore.py ec      error correction as found (works with the camera off)
  python restore.py rig     with the camera CONNECTED: plan settings (step, settle, approach,
                            exposure timeout), subject outline, subject box, highlight groups and
                            managed power, as found; the marks were unset when found and stay so
  python restore.py check   compare the host with what was found

Reads found.json beside this script (the host's plan, box, error correction and managed power at
02:05, before the install). Prints no keys.
"""
import json
import pathlib
import sys

sys.path.insert(0, 'C:/dev/blog/death-of-software/projects/strehl/outputs/shelly-power-2026-11-18')
import bench  # noqa: E402

FOUND = json.loads((pathlib.Path(__file__).resolve().parent / 'found.json').read_text(encoding='utf8'))


def idle(timeout=60):
    return bench.wait(lambda s: not s['busy'], timeout)


def send(op, **p):
    bench.cmd(op, from_state=idle(), **p)
    return idle()


def ec():
    send('error_correction', enabled=FOUND['error_correction'], max_retakes=FOUND['retakes_max'])


def rig():
    s = idle()
    assert s['connected'] and s['editable'], 'connect the camera first: ' + s['message']
    p = FOUND['plan']
    send('settings', step=p['step'], settle_ms=p['settle_ms'], approach=p['approach'],
         capture_timeout_s=p['capture_timeout_s'])
    send('subject', subject=p.get('subject'))
    # The subject sets the box to its outline's bounds: the box found goes after it.
    send('roi', roi=FOUND['roi'])
    send('highlight', highlight=p.get('highlight'))
    if FOUND['manage_stack']:
        send('power_plan', enabled=True)
    ec()


def check():
    s = idle()
    p, q = FOUND['plan'], s['plan']
    rows = [(k, q.get(k), p.get(k)) for k in ('step', 'settle_ms', 'approach', 'capture_timeout_s', 'highlight', 'subject')]
    rows += [('roi', s['roi'], FOUND['roi']), ('error_correction', s['error_correction'], FOUND['error_correction']),
             ('retakes_max', s['retakes']['max'], FOUND['retakes_max']),
             ('manage_stack', s['power']['manage_stack'], FOUND['manage_stack']),
             ('start_set', s['start_set'], FOUND['start_set']), ('end_set', s['end_set'], FOUND['end_set'])]
    for k, a, b in rows:
        print(k, 'OK' if a == b else 'DIFFERS', '' if a == b or k == 'subject' else (a, b))


if __name__ == '__main__':
    {'ec': ec, 'rig': rig, 'check': check}[sys.argv[1]]()
    if sys.argv[1] != 'check':
        check()
