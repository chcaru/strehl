"""Lane restore-gear: the restoration's lines of each render's log, and the store it read and left.

  python lines.py <tag> [<tag> ...]  > results/<name>.txt

For each tag under C:/strehl-scratch/impl/restore-gear/out/: the log's first line (arms), every line that mentions
the restoration, its tiles, its cutoffs or its plan, and the fits in store-after.json (capture, f-number, lens,
focus, green, tiles, origin).
"""
import json
import pathlib
import sys

OUT = pathlib.Path('C:/strehl-scratch/impl/restore-gear/out')
KEYS = ('optical restore', 'reference tiles', 'cutoff', 'blend transfer', 'detail          :', 'in-focus tiles',
        'noise gate', 'depth map', 'restore gear', 'R: ', 'G: ', 'B: ', 'confident mass', 'exit ')

for tag in sys.argv[1:]:
    d = OUT / tag
    print('==', tag)
    log = (d / 'log.txt').read_text(encoding='utf-8', errors='replace').splitlines()
    print(log[0])
    for line in log[1:]:
        s = line.strip()
        if any(k in line for k in KEYS) and 'ui-progress' not in line and not s.startswith('{'):
            print('  ' + s[:900])
    st = d / 'store-after.json'
    if st.exists():
        fits = json.loads(st.read_text())['fits']
        print('  store after: %d fits' % len(fits))
        for f in fits:
            print('    %s f/%s lens %s focus %.0f green %.3f residual %.4f tiles %s origin %s' % (
                f['capture'], f['f_number'], f['lens_type3'], f['focus'], f['green'], f['residual'], f['tiles'],
                f['origin'][:20]))
    else:
        print('  store after: none written')
    sha = (d / 'sha256.txt')
    if sha.exists():
        print('  ' + ' '.join(sha.read_text().split()))
