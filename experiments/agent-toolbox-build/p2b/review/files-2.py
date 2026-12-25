"""Format 2 and the merge step, from outside: the reviewer's own checks by the small program alone.

  python files-2.py <strehl-history> <strehl-history of format 1> <fresh folder>

`turn` does what a window does: a step, then the settings file, and nobody says that it was saved.
"""
import hashlib
import json
import random
import shutil
import subprocess
import sys
from pathlib import Path

NEW, OLD, OUT = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve()
OUT.mkdir(parents=True)
SLIDERS = ('exposure', 'contrast', 'highlights', 'shadows', 'whites', 'blacks', 'vibrance', 'saturation',
           'temperature', 'tint')
PLAIN = {'version': 1, 'global': {k: 0.0 for k in SLIDERS}, 'regions': [],
         'hdr': {'reference_white_nits': 203.0, 'peak_nits': 1000.0, 'quality': 90, 'speed': 6}}
EDITS, FILE, PHOTO = OUT / 'made.strehl-edits.json', OUT / 'made.strehl-history.jsonl', OUT / 'made.tiff'


def ask(call, person=False, program=NEW, **more):
    run = subprocess.run([str(program), *(['--person'] if person else [])], text=True, encoding='utf-8',
                         capture_output=True, input=json.dumps({'call': call, 'edits': str(EDITS)} | more))
    return json.loads(run.stdout)


def end(now):
    return {'seen': now['last'], 'seen_check': now['check'], 'from': now['last'], 'from_check': now['check']}


def step(person=False, by='agent r', **sliders):
    now = ask('begin', person)
    if 'refused' in now:
        return now
    now['settings']['global'] |= sliders
    return ask('step', person, settings=now['settings'], **({} if person else {'by': {'kind': 'agent', 'name': by}}), **end(now))


def save(state):
    EDITS.write_text(json.dumps(state), 'utf-8')


def signed(line):
    body = json.dumps({k: v for k, v in line.items() if k != 'check'}, separators=(',', ':'), ensure_ascii=False)[:-1]
    return f'{body},"check":"{hashlib.sha256(body.encode()).hexdigest()[:16]}"}}'


def fresh(photo=None):
    for p in OUT.glob('*'):
        shutil.rmtree(p) if p.is_dir() else p.unlink()
    save(PLAIN)
    if photo is not None:
        PHOTO.write_bytes(photo)


def globals_of(got):
    return {k: v for k, v in got['settings']['global'].items() if v}


def a_history(rng, turns):
    """Random turns of three hands; after each the file is written, or it is left for a while. What stood after
    every line is kept."""
    states = {}
    for _ in range(turns):
        what = rng.random()
        if what < .2:
            got = ask('undo', True)
        elif what < .3:
            got = ask('undo', by={'kind': 'agent', 'name': 'one'})
        elif what < .36:
            got = ask('keep', True, name=f'v{rng.random()}', seen=ask('begin', True)['last'],
                      seen_check=ask('begin', True)['check'])
        else:
            hand = rng.choice(('person', 'one', 'two'))
            got = step(hand == 'person', hand, **{rng.choice(('exposure', 'tint', 'shadows')): rng.randint(-9, 9) / 2})
        if 'refused' in got:
            continue
        states[got['last']] = ask('settings')['settings']
        if rng.random() < .8:
            save(states[got['last']])
    return states


def older():
    """The program of format 1 at every length of random histories of format 2."""
    rng = random.Random(4)
    count = {'refused by name': 0, 'read right': 0, 'WRONG': 0, 'the file was changed': 0}
    for _ in range(4):
        fresh(b'photo' * 40_000)
        states = a_history(rng, 14)
        lines = FILE.read_text('utf-8').splitlines(keepends=True)
        for n in range(1, len(lines)):
            text = ''.join(lines[:n + 1])
            stood = states.get(n) or next(states[k] for k in range(n, 0, -1) if k in states)
            FILE.write_text(text, 'utf-8', newline='')
            save(stood)
            got = ask('settings', program=OLD)
            begun = ask('begin', True, program=OLD)
            newer = 'a newer Strehl wrote line' in str(got.get('refused') or got.get('read_only'))
            if newer:
                count['refused by name'] += 1
                count['the file was changed'] += FILE.read_text('utf-8') != text or 'refused' not in begun
            elif got.get('found') is None and globals_of(got) == {k: v for k, v in stood['global'].items() if v}:
                count['read right'] += 1
            else:
                count['WRONG'] += 1
                print('   ', n, got.get('found'), got.get('read_only'), lines[n][:200])
    print('--- a program of format 1 at every length of 4 random histories:', count)


def by_the_new_one():
    """The same lengths read by the new program: does it ever take its own save for another hand's?"""
    rng, wrong, all_ = random.Random(9), 0, 0
    for _ in range(4):
        fresh(b'photo' * 40_000)
        states = a_history(rng, 14)
        lines = FILE.read_text('utf-8').splitlines(keepends=True)
        for n in range(2, len(lines)):
            for held in [k for k in states if k <= n][-2:]:
                FILE.write_text(''.join(lines[:n + 1]), 'utf-8', newline='')
                save(states[held])
                got = ask('settings')
                all_ += 1
                if got.get('found') or got.get('read_only') or got['noticed']:
                    wrong += 1
                    print('   ', n, held, got.get('found'), got.get('read_only'), got['noticed'])
    print(f'--- the new program at every length, with the last state or the one before in the file: {all_} looks, '
          f'{wrong} false steps')


def damage():
    print('--- damage in a file of format 2')
    fresh(b'photo' * 40_000)
    for i in range(6):
        got = step(i % 2 == 0, tint=float(i + 1))
        save(got['settings'])
    whole = FILE.read_text('utf-8').splitlines()
    n = next(i for i, l in enumerate(whole) if '"pins"' in l)
    line = json.loads(whole[n])
    cases = {
        'the pins of a line name another line, its check left': whole[n].replace('"pins":[[', '"pins":[[9'),
        'the same with a right check': signed(line | {'pins': [[line['pins'][0][0] - 1] * 2]}),
        'the pins name a line that comes later, right check': signed(line | {'pins': [[99, 99]]}),
        'needs taken away, right check': signed({k: v for k, v in line.items() if k != 'needs'}),
        'needs 3, right check': signed(line | {'needs': 3}),
        'cut in half': whole[n][:len(whole[n]) // 2],
    }
    for name, spoilt in cases.items():
        text = '\n'.join(whole[:n] + [spoilt] + whole[n + 1:]) + '\n'
        FILE.write_text(text, 'utf-8', newline='')
        got = ask('settings')
        print(f'  {name}: noticed {got.get("noticed")}, shut {got.get("read_only") or got.get("refused")}, found '
              f'{got.get("found")}, stands {globals_of(got) if "settings" in got else None}; bytes left '
              f'{FILE.read_text("utf-8") == text}')


def record_of(light, recipe='r = 1', marks=''):
    PHOTO.write_bytes(light)
    PHOTO.with_name('made.tiff.recipe.toml').write_text(recipe, 'utf-8', newline='')
    PHOTO.with_name('made.tiff.made.toml').write_text(
        f'picture_sha256 = "{hashlib.sha256(light).hexdigest()}"\n'
        f'recipe_sha256 = "{hashlib.sha256(recipe.encode()).hexdigest()}"\n{marks}', 'utf-8', newline='')


def merges():
    print('--- merged again')
    one, two = b'1' * 3_000_000, b'2' * 3_000_000
    fresh(one)
    step(True, exposure=-0.5)
    near = bytearray(one)
    near[1_100_000:1_100_900] = b'9' * 900                       # between two of the sixteen pieces that are read
    record_of(bytes(near))
    got = ask('merged again', by={'kind': 'agent', 'name': 'r'}, **end(ask('settings')))
    print('  a new master of the same length that differs in one small place:', got.get('refused') or got['done']['lines'])
    record_of(two)
    PHOTO.write_bytes(b'3' * 3_000_000)
    now = ask('settings')
    print('  by an agent, where the record names another picture:',
          ask('merged again', by={'kind': 'agent', 'name': 'r'}, **end(now)).get('refused'))
    whose = json.loads(FILE.read_text('utf-8').splitlines()[0])['whose']
    PHOTO.write_bytes(one)
    now = ask('settings')
    other = {'kind': 'merge', 'what': {'now': whose | {'name': 'x.tiff', 'print': '0' * 16}, 'was': whose}, 'marks': []}
    got = ask('record', by={'kind': 'agent', 'name': 'r'}, **other, **end(now))
    print('  a step of the kind merge through "record", by an agent:', got.get('refused') or got['done']['lines'],
          '| the picture:', got.get('picture'))
    fresh(one)
    step(True, exposure=-0.5)
    record_of(two)
    got = ask('merged again', by={'kind': 'agent', 'name': 'r'}, **end(ask('settings')))
    print('  with its record:', got.get('refused') or got['done']['lines'], '| the picture:', got['picture'])
    got = ask('undo', by={'kind': 'agent', 'name': 'r'}, number=got['last'], **{k: v for k, v in end(got).items() if 'from' not in k})
    print('  taken back, no old file:', got.get('picture'))
    (OUT / 'made-old.tiff').write_bytes(two[:-1] + b'7')
    print('  another file of the same length there:', ask('report')['picture'])
    (OUT / 'any name.TIF').write_bytes(one)
    print('  the old one under any name:', ask('report')['picture'])
    lines = [json.loads(l) for l in FILE.read_text('utf-8').splitlines()]
    print('  is a path written?', any(str(OUT)[3:20].replace('\\', '\\\\') in l for l in FILE.read_text('utf-8').splitlines()),
          '| needs of the merge line:', next(l['needs'] for l in lines if l.get('kind') == 'merge'))


older()
by_the_new_one()
damage()
merges()
