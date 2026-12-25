"""Is the shortest exposure read at all? The short stack with every 1/30 s shot exchanged BEFORE the run for that of plane 12."""
import sys; sys.argv = ['x']; src = open('t-break.py').read().split("\ncase(")[0]; exec(src)
def before(name, shots, other):
    d = links('short')
    for s in shots:
        f = d / 'made' / f'shot-{s:04}.ARW.straw'; os.unlink(f); os.link(H / 'made/short/made' / f'shot-{other:04}.ARW.straw', f)
    r = stack('s2', 'short', 'b30-' + name, PITS, folder=d); print(name, 'exit', r[0], {k: v[1] for k, v in r[4].items() if 'tiff' in k}, [x[:260] for x in r[1] if 'highlights  ' in x and 'fused (' in x], flush=True)
before('as it is', [], 0); before('plane 6, shot 69', [69], 141); before('plane 6, all four of 1-30 s', [69, 70, 71, 72], 141); before('plane 10, shot 117', [117], 141); before('plane 10, 1-3 s shot 113', [113], 137)
for s, n in ((117, 'plane 10'), (105, 'plane 9'), (129, 'plane 11')): case('short', f'shortest-{n[-2:].strip()}', f'the shortest of {n} becomes that of plane 13', s, 153)
r = stack('s2', 'short', 'again', PITS); print('short form again: exit', r[0], r[3])
