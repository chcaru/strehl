"""After a pass, in the same hold: cancel the desktop's automatic stack, then block its cache folder so no other starts.

The heating hold belongs to the desktop that took it, so that desktop is not ended while the hold is wanted.
"""
import json
import os
import time

import jav


def acts():
    rc, j, err = jav.ctl(['snapshot'])
    a = ((jav.find(j or {}, 'activities') or {}).get('activities') or {}).get('current') or []
    return [{k: x.get(k) for k in ('kind', 'state', 'phase', 'title', 'done', 'total')} for x in a]


def main():
    t0, calm = time.time(), 0
    while time.time() - t0 < 120 and calm < 12:
        jav.beat()
        a = acts()
        words = json.dumps(a)
        stack = [x for x in (a or []) if x['kind'] in ('stack', 'render') and x['state'] in ('running', 'waiting', 'queued')]
        if stack or time.time() - t0 < 6:
            jav.say('activities', words[:500])
        if stack:
            try:
                jav.call('cancel_stack')
                jav.say('automatic stack: cancel asked')
            except RuntimeError as e:
                jav.say('cancel:', e)
            calm = 0
            time.sleep(4)
        else:
            calm += 1
        time.sleep(2)
    p = jav.BASE / 'local-works' / 'strehl' / 'warpmaps'
    if p.is_dir():
        for _ in range(10):
            try:
                os.rename(p, p.with_name('warpmaps-' + time.strftime('%H%M%S')))
                break
            except OSError as e:
                jav.say('cache folder busy', e)
                time.sleep(2)
        p.write_text('a file on purpose: keeps the test desktop from stacking')
    jav.say('cache blocked:', p.is_file(), '| processes', jav.processes())


main()
