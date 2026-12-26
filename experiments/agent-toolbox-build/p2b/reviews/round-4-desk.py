"""The fourth round in running desktops without a window, all in scratch folders.

  python round-4-desk.py <this build's strehl-ui> <a strehl-ui of before> <strehl-history> <fresh folder> [parts, as abc]

a: the setting off, this build beside the one before part b: other commands than `review/desk.py off`, every file of the
   run and of the library compared; and the same with one slider a little off, and with the setting on, which must differ.
b: a library that this build opened once with the setting on, then an older desktop on it: may a layer be laid?
c: this build with the setting OFF has the photograph open while a layer is laid.
"""
import hashlib
import json
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve()
WT = next((p for p in HERE.parents if (p / 'scripts/bench').is_dir()), None) or Path('C:/strehl-scratch/impl/wt/tb-review-p2b')
WANTED = sys.argv[5] if len(sys.argv) > 5 else 'abc'
OTHER = WT / 'experiments/agent-toolbox-build/p2b/reviews/round-3-desk.py'
argv, sys.argv = sys.argv, sys.argv[:5]
space = {'__file__': str(OTHER), '__name__': 'round_3'}
exec(OTHER.read_text('utf-8').split('\nfor k in WANTED:')[0], space)        # its helpers, and none of its parts
ME, NEW, OLD, Desk, Room, say, lay, export, number = (space[k] for k in 'ME NEW OLD Desk Room say lay export number'.split())
WING = {'id': 'wing', 'label': 'the wing', 'kind': 'other',
        'region': {'kind': 'ellipse', 'center': [0.4, 0.55], 'radius': [0.1, 0.15]}}


def tree(room, d):
    """Every file of the run and of the desktop's library, by its bytes. Of what has a time or a folder's name in it, the name alone."""
    out = {}
    for root, name in ((room.run, 'run'), (d.state / 'library', 'library')):
        for p in sorted(root.rglob('*')):
            if p.is_file():
                out[f'{name}/{p.relative_to(root).as_posix()}'] = hashlib.sha256(p.read_bytes()).hexdigest()[:12]
    return out


def work(name, exe, on=False, contrast=8.0):
    room, said = Room(name), []
    with Desk(room, exe, on) as d:
        for op, fields in (
                ('set_adjustments', {'adjustments': {'contrast': contrast, 'highlights': -30.0}}),
                ('set_adjustments', {'adjustments': {'whites': contrast, 'blacks': -4.0, 'vibrance': 12.0}}),
                ('annotate', {'annotation': WING}),
                ('set_adjustments', {'adjustments': {'exposure': -0.35, 'saturation': 9.0}, 'region_id': 'wing'}),
                ('set_key_area', {'region_id': 'wing', 'choice': 'keep'}),
                ('clear_ground_spot', {'at': [0.03, 0.04]}), ('restore_ground_spots', {}),
                ('set_relief', {'strength': 0.25}), ('undo', {}), ('redo', {}), ('undo', {}),
                ('place_plate', {'fill': 0.8}), ('set_plate', {}), ('undo', {}),
                ('save_edit_version', {'name': 'first'}),
                ('set_adjustments', {'adjustments': {'contrast': -20.0}}),
                ('switch_step', {'step': 1, 'on': False}), ('remove_annotation', {'id': 'wing'}), ('undo', {})):
            got = d.do(op, **fields)
            said.append((op, bool(got.get('error')), json.dumps(d.snap()['development'], sort_keys=True)))
            time.sleep(.6)
        s = d.snap()
        versions = s['photo_history'].get('versions') or []
        if versions:
            got = d.do('restore_edit_version', id=versions[0]['id'])
            said.append(('restore', bool(got.get('error')), json.dumps(d.snap()['development'], sort_keys=True)))
        time.sleep(3)
        for more in ({'format': 'png'}, {'format': 'tiff', 'color_space': 'display_p3'}, {'format': 'jpeg', 'quality': 91},
                     {'format': 'avif', 'quality': 80, 'speed': 10}):
            got = d.do('export', file_name='made-' + more['format'], **more)
            said.append(('export ' + more['format'], got.get('error') and str(got['error'])[:80], ''))
            time.sleep(6)
        files = tree(room, d)
    return room, said, files, versions


def part_a():
    print('a. The setting off, and before part b')
    arms = {'before': work('a-before', OLD), 'this': work('a-this', NEW), 'one slider 0.5 off': work('a-other', NEW, contrast=8.5),
            'the setting on': work('a-on', NEW, on=True)}
    base = arms['before']
    say('refused in the build before', [(o, b) for o, b, _ in base[1] if b])
    say('versions', len(base[3]))
    for name, (_, said, files, _v) in arms.items():
        strange = {k for k in files.keys() | base[2].keys() if files.get(k) != base[2].get(k)}
        say(f'{name}: {len(said)} commands the same', said == base[1])
        say(f'{name}: {len(files)} files, {len(strange)} differ', sorted(strange)[:14])
        say(f'{name}: a word of what is kept', [k for k in files if 'keeps' in k])


def part_b():
    print('b. Opened once with the setting on, then an older desktop')
    room = Room('b')
    try:
        lay(room)
        say('FAIL: laid before anybody opened it')
    except Exception as why:                                # noqa: BLE001
        say('nobody opened it', str(why)[:230])
    with Desk(room, NEW, True) as d:
        d.do('set_adjustments', ME, adjustments={'exposure': 0.2})
        time.sleep(3)
    say('the word in the run\'s own folder', (room.run / 'strehl-keeps.json').exists())
    with Desk(room, OLD, False) as d:
        s = d.snap()
        say('the older one has it open', {k: s.get(k) for k in ('error', 'status') if s.get(k)})
        try:
            say('a layer now', lay(room))
        except Exception as why:                            # noqa: BLE001
            say('a layer now is refused', str(why)[:230])
        time.sleep(4)
        say('its export', export(d, room, 'older-open', None))
        say('a slider', d.do('set_adjustments', None, adjustments={'contrast': 7.0}).get('error') or 'done')
        time.sleep(3)
        s = d.snap()
        say('it says', {k: s.get(k) for k in ('error', 'status') if s.get(k)})
    say('settings afterwards', number(room))
    with Desk(room, OLD, False) as d:
        say('opened again by the older one: its export', export(d, room, 'older-again', None))
        say('   says', {k: d.snap().get(k) for k in ('error', 'status')})
    say('settings afterwards', number(room))


def part_c():
    print('c. This build with the setting off has it open')
    room = Room('c')
    with Desk(room, NEW, True) as d:
        d.do('set_adjustments', ME, adjustments={'exposure': 0.2})
        time.sleep(3)
    with Desk(room, NEW, False) as d:
        say('before', export(d, room, 'plain', None))
        lay(room)
        time.sleep(5)
        say('settings', number(room))
        say('its export', export(d, room, 'open', None))
        s = d.snap()
        say('it says', {k: s.get(k) for k in ('error', 'status') if s.get(k)})
        say('a slider', d.do('set_adjustments', None, adjustments={'contrast': 7.0}).get('error') or 'done')
        time.sleep(3)
        s = d.snap()
        say('it says', {k: s.get(k) for k in ('error', 'status') if s.get(k)})
        say('its export after that', export(d, room, 'open-2', None))
    say('settings afterwards', number(room))


for k in WANTED:
    globals()[f'part_{k}']()
