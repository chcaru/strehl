"""Round five, (a): a person and a script change one slider, both having seen the same line. What does the second one get, in either order?"""
from kit import *
OUT = R / 'tmp' / f'seen-{time.time_ns()}'; OUT.mkdir(parents=True); ST = OUT / 's'
def ask(e, now, v, person, at='contrast'):
    s = json.loads(json.dumps(now['settings'])); s['global'][at] = v; k = {} if person else {'by': {'kind': 'agent', 'name': 'script'}}
    return model(HEAD, e, ST, 'step', person, True, settings=s, seen=now['last'], seen_check=now['check'], **{'from': now['last'], 'from_check': now['check']}, **k)
short = lambda g: g.get('refused', '')[:260] or f"accepted, line {g['done']['lines']}, lines it had not seen {g['done']['unseen']}, noticed {g['noticed']}"
for name, order, at in (('the script first, the person second, the same slider', (0, 1), ('contrast', 'contrast')), ('the person first, the script second, the same slider', (1, 0), ('contrast', 'contrast')), ('the script first, the person second, two sliders', (0, 1), ('tint', 'contrast')), ('the person first, the script second, two sliders', (1, 0), ('contrast', 'tint'))):
    e = made(OUT / name.replace(' ', '-').replace(',', ''), 90, 60) / 'result.strehl-edits.json'; step(HEAD, e, ST, lambda s: s['global'].update(exposure=.1), True); now = model(HEAD, e, ST, 'begin', True); say('== ' + name)
    for who, a in zip(order, at): say('  the person' if who else '  the script', short(ask(e, now, 20. if who else 10., bool(who), a)))
    g = model(HEAD, e, ST, 'settings')['settings']['global']; say('  stands', {k: g[k] for k in ('contrast', 'tint')})
e = made(OUT / 'more', 90, 60) / 'result.strehl-edits.json'; step(HEAD, e, ST, lambda s: s['global'].update(exposure=.1), True); now = model(HEAD, e, ST, 'begin', True); ask(e, now, 20., True); g = ask(e, now, 10., False); say('== what the script is told', g['done']); say('   its line', (e.with_name('result.strehl-history.jsonl').read_text('utf-8').splitlines()[-1])[:420])
e = made(OUT / 'two', 90, 60) / 'result.strehl-edits.json'; step(HEAD, e, ST, lambda s: s['global'].update(exposure=.1), True); now = model(HEAD, e, ST, 'begin', True); ask(e, now, 11., False); g = ask(e, now, 12., False); say('== two scripts, the same slider: the second is told', g['done']); say('   stands', model(HEAD, e, ST, 'settings')['settings']['global']['contrast'])
