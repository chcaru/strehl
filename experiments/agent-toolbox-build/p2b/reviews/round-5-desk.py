"""The fifth round in running desktops without a window, all in scratch folders.

  python round-5-desk.py <this build's strehl-ui> <the strehl-ui of round four> <strehl-history> <fresh folder> [parts, as cde]

c: `round-4-desk.py` part c, with the person's word written first, as strehl_edit::allow_layers writes it.
d: settings of number 3 (a layer that owes something) before a desktop that knows number 2 alone, its setting on and off.
e: the photograph as a render leaves it (result.tiff with its tone, master.tiff beside it): a layer that owes, exported by the window.
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
import tifffile

HERE = Path(__file__).resolve()
WT = next((p for p in HERE.parents if (p / 'scripts/bench').is_dir()), None) or Path('C:/strehl-scratch/impl/wt/tb-review-p2b')
WANTED = sys.argv[5] if len(sys.argv) > 5 else 'cde'
OTHER = WT / 'experiments/agent-toolbox-build/p2b/reviews/round-4-desk.py'
argv, sys.argv = sys.argv, sys.argv[:5]
space = {'__file__': str(OTHER), '__name__': 'round_4'}
exec(OTHER.read_text('utf-8').split('\nfor k in WANTED:')[0], space)
ME, NEW, OLD, Desk, Room, say, lay, export, number = (space[k] for k in 'ME NEW OLD Desk Room say lay export number'.split())


def word(room):
    (room.dir / 'strehl-keeps.json').write_text(json.dumps({'format': 2, 'settings_number': 3, 'said_by': 'a person'}, indent=2), 'utf-8')


def room_with_word(name):
    room = Room(name)
    word(room)
    return room


def part_c():
    space['Room'] = room_with_word
    space['part_c']()
    space['Room'] = Room


def owing(room, **more):
    """A layer that owes: handed to the model as the bench hands it, with the words of another pass."""
    import bench.history as bh
    s = space['OTHER']
    S = type('P', (bh.Kept,), {'settings_file': room.edits, 'folder': room.run, 'author': 'agent c', 'size': (900, 600), 'turn': 0})()
    a = np.zeros((200, 200, 3), 'f4') + (.95, .7, .1)
    parts = (a, np.ones((200, 200), 'f4'), (350, 200), {'marks': ['mixed'], 'what': {'light': 'a picture'}, 'reads': 'nothing',
             'owed': ['NOT TIMED', 'the pass crossed: X = 1: no timing of it'], 'passes': []})
    return bh._lay(S, bh._PLAIN | {'after': 'curve', 'name': 'the other light'} | more, parts)


def saved(d):
    time.sleep(3)
    return {k: v for k, v in d.snap().items() if k in ('error', 'status') and v}


def part_d():
    print('d. Number 3 before a desktop of round four, which knows number 2')
    for on in (True, False):
        room = room_with_word(f'd-{on}')
        with Desk(room, NEW, True) as d:
            d.do('set_adjustments', ME, adjustments={'exposure': 0.2})
            time.sleep(2)
        say('laid', owing(room).lines)
        before = room.edits.read_bytes()
        lines = room.lines.read_bytes()
        say('settings', number(room))
        with Desk(room, OLD, on) as d:
            s = d.snap()
            say(f'round four, its setting {"on" if on else "off"}: says', {k: s.get(k) for k in ('error', 'status') if s.get(k)})
            say('   the history', {k: s.get('history', {}).get(k) for k in ('on', 'open', 'why_not')} if on else 'off')
            say('   its export', export(d, room, 'older', ME if on else None))
            say('   a slider', d.do('set_adjustments', ME if on else None, adjustments={'contrast': 7.0}).get('error') or 'done')
            say('   then', saved(d))
        say('   the settings file is untouched', room.edits.read_bytes() == before)
        say('   the history is untouched', room.lines.read_bytes() == lines)
        with Desk(room, NEW, True) as d:
            s = d.snap()
            say('   this build again: layers', len(s['development'].get('layers', [])))
            say('   its export', export(d, room, 'this'))


def part_e():
    print('e. result.tiff and master.tiff, as a render leaves them')
    room = room_with_word('e')
    y, x = np.mgrid[:600, :900].astype('f4')
    body = np.clip(1 - np.hypot((x - 450) / 260, (y - 300) / 170) ** 2, 0, 1)
    tifffile.imwrite(room.run / 'master.tiff', np.stack([body * .5, body * .3, body * .2], -1).astype('f4') + 1e-3, photometric='rgb', metadata=None,
                     description='Strehl scene-linear master v1; RGB32Float; BT.709 primaries; D65; linear transfer; unclipped pre-tone values; 1.0 is '
                     'sensor-normalized reference white.')
    with Desk(room, NEW, True) as d:
        d.do('set_adjustments', ME, adjustments={'exposure': 0.2})
        time.sleep(2)
        n = owing(room).lines[0]
        time.sleep(4)
        s = d.snap()['history']
        say('the window', {k: s.get(k) for k in ('layers_allowed', 'noticed', 'of_the_layers')})
        say('   its steps', [r['says'] for r in s['steps']])
        for name, more in (('sdr', {}), ('hdr', {'format': 'avif', 'hdr': True, 'speed': 10})):
            got = export(d, room, name, **more)
            say('   ' + name, got)
            for note in room.dir.rglob(f'{name}.*.made.toml'):
                say('      beside it', ' ; '.join(note.read_text('utf-8').splitlines()[2:])[:300])
        say('   off', d.do('switch_step', ME, step=n, on=False).get('error') or 'done')
        time.sleep(2)
        say('   settings', number(room))
        say('   back, by an agent', d.do('switch_step', ME, step=n, on=True).get('error') or 'done')
        time.sleep(2)
        word_file = room.dir / 'strehl-keeps.json'
        d.do('switch_step', ME, step=n, on=False)
        time.sleep(2)
        word_file.write_text('{"format": 2, "settings_number": 1, "said_by": "a person"}', 'utf-8')
        say('   the word taken back: back, by an agent', str(d.do('switch_step', ME, step=n, on=True).get('error') or 'done')[:200])
        time.sleep(2)
        say('   settings', number(room))


for k in WANTED:
    globals()[f'part_{k}']()
