"""The setting off: the words of the refusal over a hold, and whether what they advise is true there. And the report, main against head."""
from kit import *
OUT = R / 'tmp' / f'ow-{time.time_ns()}'; OUT.mkdir(); ST = OUT / 'st'
def heal(x, y): return {'center': [x, y], 'radius': [.012, .018], 'source_offset': [.05, .02], 'enabled': True}
for k, exe in (('main', MAIN), ('head', HEAD)):
    for on in (False, True):
        d = OUT / f'{k}-{on}'; made(d, 90, 60); e = d / 'result.strehl-edits.json'
        s = lambda f, p=False: step(exe, e, ST, f, p, on=on)
        s(lambda s: s.update(relief=.5), True)
        model(exe, e, ST, 'hold', True, on=on, name='mine', place={'shape': {'kind': 'ellipse', 'center': [.7, .5], 'radius': [.03, .03]}})
        say(f'{k}, setting {"on" if on else "off"}: an agent covers a crumb far from the hold', s(lambda s: s.setdefault('heals', []).append(heal(.2, .2))).get('refused', 'goes in')[-420:])
        s(lambda s: s.update(relief=.8), True); say('  after the person set Relief anew, to another strength', s(lambda s: s.setdefault('heals', []).append(heal(.2, .2))).get('refused', 'goes in')[-120:])
        s(lambda s: s.update(relief=0.), True); s(lambda s: s.update(relief=.8), True); say('  after off and on', s(lambda s: s.setdefault('heals', []).append(heal(.2, .2))).get('refused', 'goes in')[-120:])
        r = model(exe, e, ST, 'report', on=on); say('  keys of the report', sorted(r)); say('  needs', [json.loads(l).get('needs') for l in (d / 'result.strehl-history.jsonl').read_text('utf-8').splitlines()])
