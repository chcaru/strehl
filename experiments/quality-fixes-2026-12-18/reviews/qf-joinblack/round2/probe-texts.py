"""Probe: the shelf says in words what each value of a switch does. Fails today: `colour` is offered and not described; the merge rule's text is silent on what it takes off, on its reach and on where it goes out.
    python -B probe-texts.py <root of the checkout>"""
import sys, tomllib, pathlib
t=tomllib.loads((pathlib.Path(sys.argv[1])/'shelf/switches.toml').read_text('utf-8')); bad=[]
e=t['STREHL_HIGHLIGHT_EDGE']; r=t['STREHL_PYRAMID_ONE_EXPOSURE']
bad+=['EDGE: `%s` is offered and not described'%v for v in e['values'] if v!='off' and '`%s`'%v not in e['what']]
if not any(w in r['what'] for w in ('six times','6 times')): bad.append('ONE_EXPOSURE: nothing on the extra noise that is taken off (6 times)')
if 'round' not in r['what'] and 'px' not in r['what']: bad.append('ONE_EXPOSURE: nothing on the light round a glint, which it changes too')
print('\n'.join(bad) or 'sound'); sys.exit(bool(bad))
