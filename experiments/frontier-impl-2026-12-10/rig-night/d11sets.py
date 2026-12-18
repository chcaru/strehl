"""Lane rig-night11: fixed-plane sets for the quality hunt (blocks C, C2, D, E, F and the requests), as survey runs
(no hold taken; a standing hold stays through them), each run moved off D: at once into
<STREHL_RIG_KEEP>/<block>/ and listed in <STREHL_RIG_KEEP>/captures-night11.json.

    python d11sets.py BLOCK POS LAMP SPEC [SPEC ...] [--rounds N] [--move-away UNITS]
        SPEC   ISO:SECONDS:GROUPS (four-shot), e.g. 100:8:16 or 320:2.5:4
        LAMP   on | off (off: the lamp's plug is cut and read 0 W first; on: lit through the host)
        --rounds N        interleave: N rounds, each SPEC's GROUPS split evenly over the rounds (A B C A B C)
        --move-away U     before every group, move the lens U units away and back (C2's settle check)

Each run is one group or one SPEC's groups at one ISO and shutter (an ISO change needs its own run). Before and after
every run: the hold rows, the thermostat. One JSON line per run.
"""
import json
import pathlib
import sys
import time

import d8arm
import day2
import nl
from nl import fr, rigx

KEEP0 = pathlib.Path(fr.KEEP)
INDEX = KEEP0 / 'captures-night11.json'


def out(**kw):
    kw['at'] = time.strftime('%H:%M:%S')
    print(json.dumps(kw), flush=True)


def hold_state():
    s = rigx.state()
    return [(x['state'], x.get('ended'), x.get('standing')) for x in d8arm.rows(s)], (s.get('holds') or {}).get('alerts')


def index_add(row):
    j = json.loads(INDEX.read_text()) if INDEX.exists() else {'sets': []}
    j['sets'].append(row)
    INDEX.write_text(json.dumps(j, indent=1))


def run(block, pos, lamp, iso, seconds, groups, move_away, note):
    code = fr.code_for(seconds)
    tag = '%s-iso%d-%gs-%s' % (block, iso, seconds, time.strftime('%H%M%S'))
    rows0, al0 = hold_state()
    th0 = nl.tread('before ' + tag)
    t0 = time.time()
    if move_away:
        for g in range(groups):
            nl.beat(tag)
            rigx.settled()
            rigx.cmd('focus', target=pos + move_away)
            rigx.wait(lambda q: not q['busy'] and q.get('position') == pos + move_away, 120)
            rigx.cmd('focus', target=pos)
            rigx.wait(lambda q: not q['busy'] and q.get('position') == pos, 120)
            fr.run_positions(tag, [pos], 800, iso, [code], 4, '%s: one group after a move of %d units and back' % (block, move_away),
                             lamp=(lamp == 'on'))
    else:
        fr.run_positions(tag, [pos] * groups, 800, iso, [code] * groups, 4,
                         '%s: %d four-shot groups at %d, ISO %d, %g s' % (block, groups, pos, iso, seconds), lamp=(lamp == 'on'))
    t1 = time.time()
    e = rigx.state().get('exposure') or {}
    iso_read, shutter_read = e.get('iso'), e.get('shutter')
    out(step='read-back', iso=iso_read, shutter=shutter_read, want=[iso, code])
    fr.KEEP = KEEP0 / block
    fr.KEEP.mkdir(parents=True, exist_ok=True)
    fr.move(tag)
    nl.complete_rows(tag)
    rows = [r for r in nl.capture_rows() if r['tag'] == tag]
    rows1, al1 = hold_state()
    th1 = nl.tread('after ' + tag)
    folders = [r['folder'] for r in rows]
    rec = {'block': block, 'tag': tag, 'focus': pos, 'iso': iso, 'shutter_s': seconds, 'shutter_code': code,
           'groups': groups, 'lamp': lamp, 'iso_read_back': iso_read, 'shutter_read_back': shutter_read, 'move_away_units': move_away or 0, 'note': note,
           'folders': folders, 'journals': [str(pathlib.Path(f) / 'events.jsonl') for f in folders],
           'frames': sum(r.get('frames_on_disk') or 0 for r in rows), 'gb': round(sum(r.get('stored_gb') or 0 for r in rows), 3),
           'start': time.strftime('%H:%M:%S', time.localtime(t0)), 'end': time.strftime('%H:%M:%S', time.localtime(t1)),
           'hold_before': rows0, 'hold_after': rows1, 'alerts_after': al1,
           'thermostat_before': [th0['mode'], th0['target_c'], th0['state'], th0['indoor_c']],
           'thermostat_after': [th1['mode'], th1['target_c'], th1['state'], th1['indoor_c']]}
    index_add(rec)
    out(**{k: rec[k] for k in ('block', 'tag', 'iso', 'shutter_s', 'groups', 'frames', 'gb', 'start', 'end', 'hold_after',
                               'thermostat_after')})


if __name__ == '__main__':
    nl.night.night_start()
    hb = nl.Heart()
    a = sys.argv[1:]
    rounds = 1
    move_away = 0
    if '--rounds' in a:
        i = a.index('--rounds'); rounds = int(a[i + 1]); a = a[:i] + a[i + 2:]
    if '--move-away' in a:
        i = a.index('--move-away'); move_away = int(a[i + 1]); a = a[:i] + a[i + 2:]
    block, pos, lamp = a[0], int(a[1]), a[2]
    specs = [tuple(x.split(':')) for x in a[3:]]
    specs = [(int(i), float(s), int(g)) for i, s, g in specs]
    if lamp == 'off':
        # 01:51: managed power lit the lamp for every survey run although its plug had been cut ("Studio light on,
        # warming for 10 s"). For a dark set managed power is switched off first (put back at the end), the lamp
        # switched off through the host and its plug cut, and the plug read before and after every run.
        s = rigx.state()
        if s['power']['manage_stack']:
            rigx.cmd('power_plan', enabled=False)
            rigx.wait(lambda q: not q['busy'] and not q['power']['manage_stack'], 60)
        rigx.set_light(False)
        p = day2.plug('light', 'off')
        time.sleep(2)
        p = day2.plug('light')
        out(step='lamp-off', plug=p, manage=rigx.state()['power']['manage_stack'])
        assert not p['output'] and (p['watts'] or 0) < 1.0, 'lamp not off'
    else:
        # 02:32: A5's first try failed ("Nothing in focus anywhere") because the dark set had left the lamp's plug cut.
        if not day2.plug('light')['output']:
            day2.plug('light', 'on')
            time.sleep(2)
        rigx.set_light(True)
        time.sleep(3)
        p = day2.plug('light')
        out(step='lamp-on', plug=p)
        assert p['output'] and (p['watts'] or 0) > 100, 'lamp not lit'
    for r in range(rounds):
        for iso, sec, g in specs:
            n = g // rounds + (1 if r < g % rounds else 0)
            if n:
                if lamp == 'off':
                    p = day2.plug('light')
                    assert not p['output'] and (p['watts'] or 0) < 1.0, 'lamp came on before a dark run'
                run(block, pos, lamp, iso, sec, n, move_away, 'round %d of %d' % (r + 1, rounds))
                if lamp == 'off':
                    p = day2.plug('light')
                    out(step='lamp-after-run', plug=p)
                    assert not p['output'] and (p['watts'] or 0) < 1.0, 'lamp came on during a dark run'
    if lamp == 'off':
        rigx.cmd('power_plan', enabled=True)
        rigx.wait(lambda q: not q['busy'] and q['power']['manage_stack'], 60)
        out(step='managed-power-back', manage=rigx.state()['power']['manage_stack'])
        day2.plug('light', 'on')
        time.sleep(2)
        rigx.set_light(True)
        time.sleep(3)
        out(step='lamp-plug-back-on', plug=day2.plug('light'))
    rigx.set_exposure(100, rigx.state()['exposure'].get('shutter'))
    out(step='done', iso_now=rigx.state()['exposure'].get('iso'))
