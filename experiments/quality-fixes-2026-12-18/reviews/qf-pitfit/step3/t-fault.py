"""How often main's own program ends with "already borrowed" on a made stack, unset, plain switches of the recipe.  python t-fault.py <who> <made> <runs> [NAME=VALUE,...]"""
import sys, collections; from made import *
who, made, n, *more = sys.argv[1:]; sw = dict(x.split('=') for x in (more[0].split(',') if more else [])); c = collections.Counter()
for i in range(int(n)):
    r = stack(who, made, 'fault', sw); bad = [x[:200] for x in r[1] if 'borrowed' in x or 'panicked' in x]; c[r[0], bool(bad), r[4].get('master.tiff', ('none',))[0]] += 1
    if bad: print(i, r[0], bad[:3], [x[:120] for x in r[1]][-6:], flush=True)
print(who, made, sw, dict(c))
