"""The unset switch: every light of this program against main's, byte for byte.   python bytes.py <program>"""
import sys

from pic import G

bad = 0
for w in ('beetle', 'scarab', 'dragonfly'):
    for mine, main in (('off', 'off'), ('relative', 'relative'), ('today', 'today'), ('pitsoff', 'today')):
        for f in ('light-card.f32', 'light-processor.f32'):
            a, b = ((G / f'folds/{p}-{w}-{x}' / f).read_bytes() for p, x in ((sys.argv[1], mine), ('main', main)))
            bad += a != b
            print(w, mine, f, len(a), 'equal' if a == b else 'DIFFERENT')
form, today = ((G / f'folds/{sys.argv[1]}-beetle-{x}/light-processor.f32').read_bytes() for x in ('pits', 'today'))
print('different:', bad, '| must differ, the form against today:', form != today)
