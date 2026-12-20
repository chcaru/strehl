"""qf-clidevelop, after the review: batches G and H as a table without the artist, copyright and description text.

    python -I recheck-table.py <scratch dir> <out.json>

Each job's arguments with the text after --artist, --copyright and --description replaced, its exit, wall time,
bytes and SHA-256, the expected SHA-256 where there is one, and whether it matched; for the two test runs, the
test lines of their output.
"""
import json
import os
import pathlib
import sys

S, OUT = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
EXPECT = {'ggs.png': '85d8d0d849a3289d', 'ggs-hdr10.avif': '6164f12af2da1264', 'ggs-Web.avif': 'e19d7da4',
          'ggs-HDR.avif': '40e49acf', 'bfly-HDR.avif': '2fe582178b843e6c', 'dfly-Web.avif': '98d0b2593657d4a8',
          'dfly-HDR.avif': '460c7544646a4a66', 'gw-Web.avif': 'a1edd36e04cad04b', 'gw-HDR.avif': '7909c2efcbf00fbd'}
HIDE = {'--artist': '<artist>', '--copyright': '<copyright>', '--description': '<description>'}
table = {'batches': []}
for n in 'GH':
    r = json.loads((S / ('result-%s.json' % n)).read_text(encoding='utf-8'))
    jobs = []
    for j in r['jobs']:
        a = j.get('args', [])
        home = os.environ['USERPROFILE']
        args = [(HIDE.get(a[i - 1], x) if i else x).replace(home, '%USERPROFILE%') for i, x in enumerate(a)]
        name = pathlib.Path(j['out']).name
        rec = {'out': name, 'exe': pathlib.Path(j.get('exe', '')).name, 'args': args, 'exit': j.get('exit'),
               'wall_s': j.get('wall_s'), 'bytes': j.get('bytes'), 'sha256': j.get('sha256'),
               'skipped': j.get('skipped')}
        if name in EXPECT:
            rec['expected_prefix'] = EXPECT[name]
            rec['equal'] = bool(j.get('sha256')) and j['sha256'].startswith(EXPECT[name])
        if name.startswith('tests-'):
            text = pathlib.Path(j['out'] + '.stdout.txt').read_text(encoding='utf-8', errors='replace')
            rec['tests'] = [l for l in text.splitlines() if l.startswith(('test ', 'test result'))]
        jobs.append(rec)
    table['batches'].append({'name': r['name'], 'probe_start': r.get('probe_start'),
                             'lowest_available_gb': r.get('lowest_available_gb'), 'jobs': jobs})
words = json.loads((S / 'words.json').read_text(encoding='utf-8'))
text = json.dumps(table, indent=1)
assert words['artist'] not in text and words['copyright'] not in text
OUT.write_text(text + '\n', encoding='utf-8')
for b in table['batches']:
    for j in b['jobs']:
        print(j['out'], j['exit'], (j['sha256'] or '')[:16], j.get('equal', ''), j.get('skipped') or '')
