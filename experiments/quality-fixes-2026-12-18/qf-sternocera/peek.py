"""A short look at a staged subject: 1.6, 6 and 25 s, single frames, the focus not changed, then the whole restore.

    JAV_BASE=<a new folder for each peek> python -B peek.py

The host puts the lens back to the place it remembers when it connects. If the camera had been on at another place than its
usual waking one (55306), that place is taken as the owner's and the frames are shot there.
"""
import sys
import time

sys.dont_write_bytecode = True
import jav  # noqa: E402
import paper  # noqa: E402

CODES = [1048586, 3932170, 16384010]
WAKES_AT = 55306


def main():
    base = jav.BASE
    (base / 'local' / 'strehl').mkdir(parents=True, exist_ok=True)
    (base / 'local' / 'strehl' / 'warpmaps').write_text('a file on purpose: keeps the test desktop from stacking')
    jav.found()
    f = jav.kept('found')
    mine = [x.split()[-1] for x in f['processes'] if ' Strehl.exe ' in x or 'headless' in x]
    if mine != ['receiver'] or (f['lens_memory'] or {}).get('kept_survey') or f['check'] != 1:
        raise SystemExit('NOT STARTED: %s, hold check %s, kept survey %s' % (
            f['processes'], f['check'], (f['lens_memory'] or {}).get('kept_survey')))
    was_lit = f['plugs']['light']['output']
    jav.say('found on:', [r for r, p in f['plugs'].items() if p['output']])
    jav.launch()
    try:
        jav.host()
        jav.arm(time.strftime('%Y-%m-%dT%H:%M', time.localtime(time.time() + 40 * 60)))
        jav.up()
        lit = time.time()
        try:
            jav.stand()
        except Exception as e:  # noqa: BLE001 - these frames measure light
            jav.say('the heating could not be held:', e, '- the frames go on without')
        s = jav.still()
        woke = (s.get('lens_restored') or {}).get('from')
        at = woke if f['plugs']['camera']['output'] and woke and abs(woke - WAKES_AT) > 20 else s['position']
        jav.say('lens: woke or found at', woke, '| put back by the host to', s['position'], '| shooting at', at)
        jav.expose(100, CODES[0], 800, 1)
        while not was_lit and time.time() - lit < 62:
            jav.beat()
            time.sleep(1)
        paper.tried('peek', lambda: paper.run('peek', at, CODES))
    except Exception as e:  # noqa: BLE001 - the restore follows in every case
        jav.say('STOPPED:', type(e).__name__, str(e)[:400])
    finally:
        jav.busy_plugs(False)
        if (base / 'camera-found.json').exists():
            jav.end()
        else:
            jav.say('no camera state was read: the guard\'s end state instead:', jav.dm.end_state())
            (base / 'disarm').touch()
        jav.after()
        if (base / 'paper-runs.jsonl').exists():
            paper.adopt()


if __name__ == '__main__':
    jav.BASE.mkdir(parents=True, exist_ok=True)
    jav.beat()
    main()
