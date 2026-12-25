"""Histories that ought to be refused, or at least named: who says what?

python files.py <strehl-history> <fresh folder>

The reviewer's own small writer, from the form of a line in part a's record: not the author's
second model, and not the model in Rust. It prints a table; `review.md` has it with the verdicts.
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

PROGRAM, OUT = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
OUT.mkdir(parents=True)
SLIDERS = ('exposure', 'contrast', 'highlights', 'shadows', 'whites', 'blacks', 'vibrance', 'saturation',
           'temperature', 'tint')
PLAIN = {'version': 1, 'global': {k: 0.0 for k in SLIDERS}, 'regions': [],
         'hdr': {'reference_white_nits': 203.0, 'peak_nits': 1000.0, 'quality': 90, 'speed': 6}}
EDITS, FILE = OUT / 'made.strehl-edits.json', OUT / 'made.strehl-history.jsonl'


def ask(call, person=False, **more):
    run = subprocess.run([str(PROGRAM), *(['--person'] if person else [])], text=True, encoding='utf-8',
                         capture_output=True, input=json.dumps({'call': call, 'edits': str(EDITS)} | more))
    return json.loads(run.stdout)


def step(person=False, by='agent r', **sliders):
    now = ask('begin', person)
    if 'refused' in now:
        return now
    now['settings']['global'] |= sliders
    end = {'seen': now['last'], 'seen_check': now['check'], 'from': now['last'], 'from_check': now['check']}
    who = {} if person else {'by': {'kind': 'agent', 'name': by}}
    return ask('step', person, settings=now['settings'], **who, **end)


def signed(line):
    """The line with a check that is right for its text."""
    line = {k: v for k, v in line.items() if k != 'check'}
    body = json.dumps(line, separators=(',', ':'), ensure_ascii=False)[:-1]
    check = hashlib.sha256(body.encode()).hexdigest()[:16]
    return f'{body},"check":"{check}"}}', check


def fresh():
    for p in OUT.glob('made.*'):
        p.unlink()
    EDITS.write_text(json.dumps(PLAIN), 'utf-8')
    step(True, exposure=-0.5)
    step(contrast=10.0)
    step(tint=4.0)
    step(True, shadows=7.0)
    return FILE.read_text('utf-8').splitlines()


def changed(line, value, sign=True):
    data = json.loads(line)
    data['changes'][0]['now'] = value
    return signed(data)[0] if sign else line.replace(json.dumps(json.loads(line)['changes'][0]['now']), json.dumps(value))


def chain(lines, start):
    """Every check from `start` on made to fit again, as a hand that knows how would do it."""
    out = lines[:start]
    prev = json.loads(lines[start - 1])['check']
    for line in lines[start:]:
        data = json.loads(line) | {'prev': prev}
        text, prev = signed(data)
        out.append(text)
    return out


def twice(line, value):
    """Another line under the same number, with a right check of its own."""
    return changed(line, value)


def wrong_prev(line):
    return signed(json.loads(line) | {'prev': '0123456789abcdef'})[0]


CASES = {
    'whole': lambda t: t,
    'a value changed, the check left': lambda t: [*t[:2], changed(t[2], 33.0, sign=False), *t[3:]],
    'a value changed, its check right': lambda t: [*t[:2], changed(t[2], 33.0), *t[3:]],
    'the same in the last line': lambda t: [*t[:4], changed(t[4], 33.0)],
    'a value changed, every check after it right': lambda t: chain([*t[:2], changed(t[2], 33.0), *t[3:]], 3),
    'a line that stands twice': lambda t: [*t[:3], t[2], *t[3:]],
    'two lines with one number': lambda t: [*t[:3], twice(t[2], 44.0), *t[3:]],
    'a line cut in half': lambda t: [*t[:2], t[2][:len(t[2]) // 2], *t[3:]],
    'the last line cut in half, line end there': lambda t: [*t[:4], t[4][:len(t[4]) // 2]],
    'the last line cut in half, no line end': lambda t: [*t[:4], t[4][:len(t[4]) // 2], None],
    'a prev that points wrong, its check right': lambda t: [*t[:3], wrong_prev(t[3]), t[4]],
    'a line gone from the middle': lambda t: [*t[:2], *t[3:]],
    'two lines gone from the end': lambda t: t[:3],
    'a program\'s step that an agent forged as the person\'s':
        lambda t: [*t, signed({'n': 5, 'at': 1798100000, 'by': {'kind': 'person', 'name': 'the person'}, 'do': 'step',
                               'kind': 'settings', 'changes': [{'at': '/global/whites', 'was': 0.0, 'now': 9.0}],
                               'marks': ['toned'], 'seen': 4, 'prev': json.loads(t[4])['check']})[0]],
    'a value out of range, its check right': lambda t: [*t[:2], changed(t[2], 4000.0), *t[3:]],
    'an undo of a line that comes later': lambda t: [*t, signed({'n': 5, 'at': 1798100000,
        'by': {'kind': 'agent', 'name': 'agent r'}, 'do': 'undo', 'of': [6], 'prev': json.loads(t[4])['check']})[0]],
}

for name, spoil in CASES.items():
    lines = spoil(fresh())
    end = b'' if lines[-1] is None else b'\n'
    FILE.write_bytes('\n'.join(l for l in lines if l is not None).encode('utf-8') + end)
    before = FILE.read_bytes()
    got = ask('settings')
    adds = step(whites=1.0)
    after = FILE.read_bytes()
    g = (got.get('settings') or {'global': {}})['global']
    print(f'\n{name}')
    print(f'  shown: contrast {g.get("contrast")}, tint {g.get("tint")}, shadows {g.get("shadows")}')
    print(f'  named: {got.get("noticed")}')
    print(f'  shut:  {(got.get("read_only") or got.get("refused") or "no").split(". What")[0]}')
    print(f'  a further step: {"refused" if "refused" in adds else "added"}; '
          f'the old bytes {"stand" if after.startswith(before) else "CHANGED"}'
          f'{"" if after != before or "refused" in adds else ", and nothing new"}')

# Undo for each author, on made histories.
print('\n--- undo, authors woven together')
fresh()


def say(what, got):
    now = ask('settings')['settings']['global']
    short = {k: now[k] for k in ('exposure', 'contrast', 'tint', 'shadows', 'whites')}
    print(f'  {what}: {got.get("refused") or "took " + str(got["done"]["took"])}\n      {short}')


def undo(person=False, by='agent r', **more):
    now = ask('report')
    who = {} if person else {'by': {'kind': 'agent', 'name': by}}
    return ask('undo', person, seen=now['last'], seen_check=now['check'], **who, **more)


say('agent r names the person\'s step 4', undo(number=4))
say('agent r, bare', undo())
say('agent r takes that undo (line 5) back', undo(number=5))
say('agent r takes the undo of the undo (6) back', undo(number=6))
say('agent r takes line 7 back: undo, four deep', undo(number=7))
say('agent s, who did nothing, bare', undo(by='agent s'))
say('agent s takes a step of agent r\'s', undo(by='agent s', number=2))
say('the person takes agent s\'s undo back', undo(True, number=9))
say('the person, bare', undo(True))
say('the person, bare', undo(True))
say('the person, bare: none is left', undo(True))
say('agent r takes the person\'s undo (12) back', undo(number=12))
say('agent r takes all the person did', undo(author='person'))

# A build that writes without asking, open since before this one's steps, writes its whole old settings.
print('\n--- an older window writes its old settings over the file')
fresh()
stale = json.loads(EDITS.read_text('utf-8'))
EDITS.write_text(json.dumps(ask('settings')['settings']), 'utf-8')      # this build has saved
ask('report')
stale['global']['exposure'] = 0.7
EDITS.write_text(json.dumps(stale), 'utf-8')
line = ask('report')['lines'][-1]
print(f'  line {line["n"]}, {line["by"]["kind"]}: {line["says"]}')
say('the person, bare', undo(True))
