"""Candidate 23, Q65: Relief moved in small steps through the control script, candidate 22 against 23, ABBA.

    python -I slider23.py slider <fresh work dir>

The control interface has no slider gesture; `set_relief` takes the same path in the app as the slider
(DevelopIntent::SetRelief). Each arm is a headless desktop on the scratch copy of the green-gold scarab: Relief goes
0 -> 1.25 -> 0 in steps of 0.05, and after each step a preview of the whole photograph (1024 px at most) is asked for. Recorded:
the seconds from the call to the preview's reply, and the picture's hash. Shown: the pictures step by step and the
time to a settled picture. NOT shown: frame times while a pointer drags the slider in a window.
"""
import base64
import hashlib
import json
import pathlib
import statistics
import subprocess
import sys
import time

import psutil

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import desk23 as D  # noqa: E402

R, work = D.R, D.work
SRC = pathlib.Path(r'C:\strehl-scratch\impl\integration\c23\r56b')
STEPS = [round(0.05 * i, 2) for i in list(range(0, 26)) + list(range(24, -1, -1))]


def ask(exe, s, command, revision):
    req = s.parent / 'request.json'
    body = {'command': command}
    if revision is not None:
        body['expected_revision'] = revision
    req.write_text(json.dumps(body), encoding='utf-8')
    rc, o, e = D.ctl(exe, s, 'call', '--request', str(req))
    if rc:
        raise RuntimeError('%s exit %d %s %s' % (command, rc, o[-300:], e[-300:]))
    return json.loads(o)


def picture(reply):
    """The base64 image, wherever the reply holds it."""
    if isinstance(reply, dict):
        if 'mime_type' in reply and 'data' in reply:
            return base64.b64decode(reply['data'])
        for v in reply.values():
            p = picture(v)
            if p:
                return p
    return None


def arm(tag, exe):
    s = work / tag / 'ready.json'
    s.parent.mkdir(parents=True)
    rc, o, e = D.ctl(exe, s, 'launch', '--grant', str(SRC / 'copies'), '--output-dir', str(work / 'out'), '--catalog',
                     str(SRC / 'cat-1' / 'c.projects.json'), '--capture-settings', str(SRC / 'capture.json'),
                     timeout=180)
    if rc:
        raise RuntimeError('launch %d %s %s' % (rc, o[-300:], e[-300:]))
    rows = []
    try:
        D.call(exe, s, {'operation': 'select_stack', 'id': D.STACK})
        D.wait_for(exe, s, lambda x: x.get('photo_ready') and x.get('active_stack') == D.STACK, 240, tag + ' open')
        psutil.cpu_percent(None)
        for i, v in enumerate(STEPS):
            if i % 10 == 0:
                D.guard()
            rev, _ = D.snap(exe, s)
            t0 = time.time()
            ask(exe, s, {'operation': 'set_relief', 'strength': v}, rev)
            t1 = time.time()
            image = picture(ask(exe, s, {'operation': 'preview', 'target': {'kind': 'final'}, 'max_side': 1024}, None))
            rows.append({'relief': v, 'set_s': round(t1 - t0, 3), 'preview_s': round(time.time() - t1, 3),
                         'sha256': hashlib.sha256(image).hexdigest() if image else None})
        load = psutil.cpu_percent(None)
    finally:
        D.shut(exe, s)
    return {'rows': rows, 'host_cpu_pct': load}


def main():
    work.mkdir(parents=True)
    res = {}
    ticket = R.acquire('slider')
    try:
        for tag, exe in (('1-c22', D.C22), ('2-c23', D.C23), ('3-c23', D.C23), ('4-c22', D.C22)):
            res[tag] = arm(tag, exe / 'Strehl.exe')
            t = sorted(r['preview_s'] for r in res[tag]['rows'])
            D.log('%s steps %d preview s median %.3f max %.3f host cpu %.0f %%' % (
                tag, len(t), statistics.median(t), t[-1], res[tag]['host_cpu_pct']))
        h = {k: [r['sha256'] for r in v['rows']] for k, v in res.items()}
        res['pictures equal in every arm'] = all(x == h['1-c22'] for x in h.values()) and None not in h['1-c22']
        res['distinct pictures'] = len(set(h['1-c22']))
        up, down = h['2-c23'][:26], h['2-c23'][25:][::-1]
        res['c23: the way down equals the way up'] = up == down
        D.log(json.dumps({k: v for k, v in res.items() if not isinstance(v, dict)}))
    except Exception as ex:
        res['failed'] = repr(ex)
        D.log('FAILED %r' % ex)
    finally:
        R.release(ticket)
    (work / 'result.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
    return 4 if 'failed' in res else 0


if __name__ == '__main__':
    sys.exit(main())
