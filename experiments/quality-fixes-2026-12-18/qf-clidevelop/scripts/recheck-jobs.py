"""qf-clidevelop, after the review: the job files for batch.py that re-check the fix (into the lane's scratch).

    python -I recheck-jobs.py <scratch dir> <test exe before the fix> <test exe after the fix>

Batch G: the `develop_cmd` unit tests with the test binary built before the fix (the new tests must fail) and
after it (all must pass); then the scarab's default identity (PNG; HDR AVIF at speed 10) and its acceptance
(owner's Web and HDR presets, a scratch copy), and the butterfly's HDR, all with `bin/strehl-p3.exe`.
Batch H: the reviewer's two pictures (dragonfly, glitter weevil), Web and HDR, with the review's own arguments
(`reviews/qf-clidevelop/make-jobs.py`): run folders read in place, artist, copyright and description from each
published file's Exif, its ModifyDate, `--seed-ground-key --side-files`.
"""
import json
import os
import pathlib
import subprocess
import sys

S, BEFORE, AFTER = pathlib.Path(sys.argv[1]), sys.argv[2], sys.argv[3]
EXE = str(S / 'bin' / 'strehl-p3.exe')
PRESETS = str(S / 'settings-copy' / 'export-presets.json')
WORDS = json.loads((S / 'words.json').read_text(encoding='utf-8'))
PICS = pathlib.Path(os.environ['USERPROFILE']) / 'Pictures' / 'Strehl'
PUB = pathlib.Path(r'D:\edited\macro\insects')
RUNS = {'dfly': (PICS / 'strehl-1797718986535-79188-0', 'dragonfly-result-Web (2).avif',
                 'dragonfly-result-HDR (2).avif'),
        'gw': (PICS / 'strehl-1797683000194-2892-1', 'glitter-weevil-result-Web (5).avif',
               'glitter-weevil-result-HDR (4).avif')}
OUT = S / 'p3'
OUT.mkdir(exist_ok=True)


def dev(master, recipe, name, *extra):
    out = OUT / name
    return {'exe': EXE, 'out': str(out),
            'args': ['develop', str(master), '--recipe', str(recipe), '--out', str(out), *extra]}


def tags(path):
    r = subprocess.run(['exiftool', '-j', '-Artist', '-Copyright', '-ImageDescription', '-ModifyDate', str(path)],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)[0]


words = ['--artist', WORDS['artist'], '--copyright', WORDS['copyright']]
g_m, g_r = S / 'inputs' / 'ggs' / 'master.tiff', S / 'inputs' / 'ggs' / 'result.strehl-edits.json'
b_m, b_r = S / 'inputs' / 'bfly' / 'master.tiff', S / 'inputs' / 'bfly' / 'result.strehl-edits.json'
test = ['develop_cmd', '--test-threads', '6']
G = [{'exe': BEFORE, 'out': str(OUT / 'tests-before-fix.txt'), 'args': test},
     {'exe': AFTER, 'out': str(OUT / 'tests-after-fix.txt'), 'args': test},
     dev(g_m, g_r, 'ggs.png'),
     dev(g_m, g_r, 'ggs-hdr10.avif', '--hdr', '--speed', '10'),
     dev(g_m, g_r, 'ggs-Web.avif', '--seed-ground-key', '--export-presets', PRESETS, '--preset', 'Web',
         '--date-time', '2026-12-20T10:37:25', *words),
     dev(g_m, g_r, 'ggs-HDR.avif', '--seed-ground-key', '--export-presets', PRESETS, '--preset', 'HDR',
         '--date-time', '2026-12-20T10:37:25', *words),
     dev(b_m, b_r, 'bfly-HDR.avif', '--seed-ground-key', '--export-presets', PRESETS, '--preset', 'HDR',
         '--date-time', '2026-12-19T14:33:19', *words)]
H = []
for pic, (run, web, hdr) in RUNS.items():
    t = tags(PUB / web)
    date = t['ModifyDate'].replace(':', '-', 2).replace(' ', 'T')
    w = []
    for opt, key in (('--artist', 'Artist'), ('--copyright', 'Copyright'), ('--description', 'ImageDescription')):
        if t.get(key):
            w += [opt, str(t[key])]
    for preset in ('Web', 'HDR'):
        H.append(dev(run / 'master.tiff', run / 'result.strehl-edits.json', '%s-%s.avif' % (pic, preset),
                     '--export-presets', PRESETS, '--preset', preset, '--date-time', date, '--seed-ground-key',
                     '--side-files', *w))
(S / 'jobs-G.json').write_text(json.dumps({'name': 'recheck tests + scarab + butterfly', 'jobs': G}, indent=1),
                               encoding='utf-8')
(S / 'jobs-H.json').write_text(json.dumps({'name': 'recheck dragonfly + weevil', 'jobs': H}, indent=1),
                               encoding='utf-8')
print(len(G), len(H), 'jobs written')
