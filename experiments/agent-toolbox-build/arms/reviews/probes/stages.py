"""The page of a switch and the words of a refusal, for EVERY switch of the register, asked of the newest program at a real kept window.
The page says of stage merge: `arms(w, {...}) shows it at a kept place`."""
from rev import *
import bench, collections
from bench import closed
A = sys.modules['bench.arms']; Hp = sys.modules['bench.help']
w = opened('scarab-1'); w2 = opened('scarab-3')
known = {k: v for k, v in closed._register().items() if k.startswith('STREHL_') and isinstance(v, dict) and 'stage' in v}
prog = A._program(None)
out = collections.defaultdict(list)
for name, about in known.items():
    values = [str(v) for v in about.get('values', ())]
    v = next((q for q in values if q != str(about.get('default'))), values[0] if values else '1')
    st = 'after' if name.startswith('STREHL_GLINT_LAYER') else about['stage']
    for fin in ((False, True) if st in ('merge', 'after') else ()):
        says = A._program_says(w2 if fin else w, prog, {name: v}, 'card', fin, None, (w2 if fin else w).build, None, None)
        word = 'taken' if says is None else A._in_words(says, known, fin)
        out[st, about.get('rung'), 'finished' if fin else 'merge only'].append((name, v, word))

# Round two: the three lists of the bench against what the newest program took.
for fin, want in ((False, A.FOLDS), (True, A.FOLDS + A.FINISHES)):
    took = {r[0] for k, rows in out.items() if k[2] == ('finished' if fin else 'merge only') for r in rows if r[2] == 'taken' or 'takes it by this source' not in r[2] and ' it takes ' in r[2]}
    print('finished', fin, 'taken by the program', len(took), 'in the lists', len(set(want)), 'only the program:', sorted(took - set(want)), 'only the lists:', sorted(set(want) - took))
print('stages', collections.Counter(a['stage'] for a in known.values()), 'rungs', collections.Counter(a.get('rung') for a in known.values()))
for k, rows in out.items():
    print('##', k, len(rows), 'taken', sum(r[2] == 'taken' for r in rows))
    for r in rows:
        if r[2] != 'taken': print('   ', r[0], '=', r[1], '->', r[2][:260])
