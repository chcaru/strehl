"""Part c in running desktops without a window, all in scratch folders.

  python round-3-desk.py <this build's strehl-ui> <a strehl-ui from before the stop> <strehl-history> <fresh folder> [parts, as 13]

With the rooms and desktops of `review/desk.py`. The older one is a build of this source from before the settings stop,
as the installed one is; the installed one is never started.
"""
import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import PIL.Image
import tifffile

HERE = Path(__file__).resolve()
WT = next((p for p in HERE.parents if (p / 'scripts/bench').is_dir()), None) or Path('C:/strehl-scratch/impl/wt/tb-review-p2b')
WANTED = sys.argv[5] if len(sys.argv) > 5 else '123'
sys.path.insert(0, str(WT / 'scripts'))
OTHER = WT / 'experiments/agent-toolbox-build/p2b/review/desk.py'
desk = {'__file__': str(OTHER), '__name__': 'desk'}
exec(OTHER.read_text('utf-8').split('\nfor part in PARTS:')[0], desk)      # its rooms, and none of its parts
ME, NEW, OLD, Desk, Room, say = (desk[k] for k in ('ME', 'NEW', 'OLD', 'Desk', 'Room', 'say'))

os.environ.update(BENCH_HISTORY=sys.argv[3], STREHL_EDIT_HISTORY='on')
from bench import history as bh                                                            # noqa: E402


def photograph(room):
    return type('P', (bh.Kept,), {'settings_file': room.edits, 'folder': room.run, 'author': 'agent c', 'size': (900, 600), 'turn': 0})()


def lay(room, after='curve', light=(.95, .7, .1), **more):
    a = np.zeros((200, 200, 3), 'f4') + light
    where = {'after': 'curve'} if after else {'before': 'curve'}
    return bh.layer(photograph(room), a, at=(350, 200), marks=['drawn'], name='a gold square', why='to be seen', **where, **more)


def export(d, room, name, who=ME, wait=60, **more):
    """What the asker is told, and the colour in the middle of the file and its marks."""
    got = d.do('export', who, file_name=name, format=more.pop('format', 'png'), **more)
    if got.get('error'):
        return got['error']
    end = time.time() + wait
    while not (found := [p for p in room.dir.rglob(f'{name}.*') if p.suffix in ('.png', '.avif')]) and time.time() < end:
        time.sleep(.3)
    time.sleep(2)
    if not found:
        s = d.snap()
        return 'no file came', {k: s.get(k) for k in ('error', 'status')}
    note = Path(str(found[0]) + '.made.toml')
    colour = PIL.Image.open(found[0]).convert('RGB').getpixel((450, 300)) if found[0].suffix == '.png' else None
    return {'middle': colour, 'in the file': b'Marked by Strehl' in found[0].read_bytes(),
            'beside it': note.read_text('utf-8')[-60:] if note.exists() else None, 'answer': got.get('data')}


def number(room):
    s = json.loads(room.edits.read_text('utf-8')) if room.edits.exists() else {}
    return s.get('version'), 'a layer' if s.get('layers') else 'no layer', s.get('global', {}).get('contrast')



def part_1():
    print('1. A layer that a window has saved, then a desktop without the stop')
    room = Room('saved')
    with Desk(room, NEW, True) as d:
        d.do('set_adjustments', ME, adjustments={'exposure': 0.2})
        say('without', export(d, room, 'plain'))
        lay(room)
        time.sleep(4)
        say('with', export(d, room, 'with'))
    say('settings: number, layer, contrast', number(room))
    with Desk(room, OLD, False) as d:
        s = d.snap()
        say('the older one opens it, and says', {k: s.get(k) for k in ('error', 'status', 'development_error') if s.get(k)})
        say('   its export', export(d, room, 'older', None))
        say('   a slider', d.do('set_adjustments', None, adjustments={'contrast': 7.0}).get('error') or 'done')
        time.sleep(3)
    say('settings afterwards', number(room))
    with Desk(room, NEW, True) as d:
        s = d.snap()
        say('this build again: layers', len(s['development'].get('layers', [])))
        say('   exposure, contrast', (d.look()['exposure'], d.look()['contrast']))
        for row in s['history']['steps']:
            say(f'   {row["n"]} {row["by"]}', f'{row["says"]}{"" if row["on"] else " OFF"}')
        say('   said', {k: s['history'].get(k) for k in ('note', 'noticed', 'of_the_layers')})


def part_2():
    print('2. A layer that no window has seen, then desktops where the history is off')
    room = Room('unseen')
    with Desk(room, NEW, True) as d:
        d.do('set_adjustments', ME, adjustments={'exposure': 0.2})
        time.sleep(2)
    lay(room)
    say('settings', number(room))
    for name, exe in (('before-the-stop', OLD), ('this-build-off', NEW)):
        with Desk(room, exe, False) as d:
            s = d.snap()
            say(f'{name}: says', {k: s.get(k) for k in ('error', 'status') if s.get(k)})
            say('   its export', export(d, room, name, None))


def part_3():
    print('3. HDR beside a layer after the curve')
    room = Room('hdr')
    y, x = np.mgrid[:600, :900].astype('f4')
    body = np.clip(1 - np.hypot((x - 450) / 260, (y - 300) / 170) ** 2, 0, 1)
    tifffile.imwrite(room.run / 'master.tiff', np.stack([body * .5, body * .3, body * .2], -1).astype('f4') + 1e-3, photometric='rgb', metadata=None,
                     description='Strehl scene-linear master v1; RGB32Float; BT.709 primaries; D65; linear transfer; unclipped pre-tone values; 1.0 is '
                     'sensor-normalized reference white.')
    with Desk(room, NEW, True) as d:
        d.do('set_adjustments', ME, adjustments={'exposure': 0.2})
        lay(room)
        time.sleep(4)
        say('the export of an HDR picture', export(d, room, 'hdr', format='avif', hdr=True, speed=10))
        say('and an SDR one', export(d, room, 'sdr'))
        s = d.snap()
        say('what the desktop says afterwards', {k: s.get(k) for k in ('error', 'status', 'last_export')})
        say('   of the layers', s['history'].get('of_the_layers'))


def part_4():
    print('4. The setting off: an agent hands set_develop settings of number 2')
    for name, exe in (('the other program', OLD), ('this build', NEW)):
        room = Room('number-2-' + name.split()[0])
        with Desk(room, exe, False) as d:
            d.do('set_adjustments', None, adjustments={'exposure': 0.2})
            time.sleep(2)
            say(f'{name}: settings before', number(room))
            recipe = d.snap()['development'] | {'version': 2, 'layers': [
                {'id': '7', 'sha256': 'ab' * 32, 'curve': 'before', 'strength': 1.0, 'marks': ['captured']}]}
            say('   it answers', d.do('set_develop', None, recipe=recipe).get('error') or 'done')
            time.sleep(3)
            say('   settings afterwards', number(room))
        with Desk(room, exe, False) as d:
            say('   opened again, a slider', d.do('set_adjustments', None, adjustments={'contrast': 7.0}).get('error') or 'done')


for k in WANTED:
    globals()[f'part_{k}']()
