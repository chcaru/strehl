"""Review of qf-clidevelop: write the two job files for batch.py (into the reviewer's scratch).

    python -I make-jobs.py <scratch dir>

Batch 1, default identity: candidate 22's strehl-cli.exe (main's crate sources) against this review's build,
develop without any new option, on the green-gold scarab (keyed recipe) and the butterfly (no backdrop), PNG
and HDR AVIF at speed 10; plus this build with `--seed-ground-key` on the scarab, whose recipe has a key.
Batch 2, the acceptance on pictures the lane did not use: the dragonfly and the glitter weevil, the owner's Web
and HDR presets (a scratch copy), artist and copyright read from each published file's own Exif (not printed),
the published file's ModifyDate; then the scarab through the Print preset (TIFF, Display P3) and through the
old options for the same settings (`--color-space display-p3`, which also embeds the recipe).
Inputs are read in place (lane copies, the owner's run folders, read-only); outputs go to the scratch dir.
"""
import json
import pathlib
import subprocess
import sys

S = pathlib.Path(sys.argv[1])
MINE = str(S / 'bin' / 'strehl-review-7a4119aed.exe')
C22 = r'C:\strehl-scratch\impl\integration\c22b\package\strehl-cli.exe'
LANE_IN = pathlib.Path(r'C:\strehl-scratch\impl\qf-clidevelop\inputs')
PRESETS = str(S / 'settings-copy' / 'export-presets.json')
PUB = pathlib.Path(r'D:\edited\macro\insects')
RUNS = {'dfly': (pathlib.Path(r'C:\Users\chris\Pictures\Strehl\strehl-1797718986535-79188-0'),
                 'dragonfly-result-Web (2).avif', 'dragonfly-result-HDR (2).avif'),
        'gw': (pathlib.Path(r'C:\Users\chris\Pictures\Strehl\strehl-1797683000194-2892-1'),
               'glitter-weevil-result-Web (5).avif', 'glitter-weevil-result-HDR (4).avif')}


def tags(path):
    r = subprocess.run(['exiftool', '-j', '-Artist', '-Copyright', '-ImageDescription', '-ModifyDate', str(path)],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)[0]


def dev(exe, master, recipe, out, *extra):
    return {'exe': exe, 'out': str(out), 'args': ['develop', str(master), '--recipe', str(recipe), '--out', str(out),
                                                 *extra]}


(S / 'b1').mkdir(exist_ok=True)
(S / 'b2').mkdir(exist_ok=True)
jobs1 = []
for pic in ('ggs', 'bfly'):
    m, r = LANE_IN / pic / 'master.tiff', LANE_IN / pic / 'result.strehl-edits.json'
    for who, exe in (('c22', C22), ('mine', MINE)):
        jobs1.append(dev(exe, m, r, S / 'b1' / ('%s-%s.png' % (pic, who))))
        jobs1.append(dev(exe, m, r, S / 'b1' / ('%s-%s-hdr10.avif' % (pic, who)), '--hdr', '--speed', '10'))
jobs1.append(dev(MINE, LANE_IN / 'ggs' / 'master.tiff', LANE_IN / 'ggs' / 'result.strehl-edits.json',
                 S / 'b1' / 'ggs-mine-seeded.png', '--seed-ground-key'))
(S / 'jobs-b1.json').write_text(json.dumps({'name': 'identity', 'jobs': jobs1}, indent=1), encoding='utf-8')

jobs2 = []
for pic, (run, web, hdr) in RUNS.items():
    t = tags(PUB / web)
    date = t['ModifyDate'].replace(':', '-', 2).replace(' ', 'T')
    words = []
    for opt, key in (('--artist', 'Artist'), ('--copyright', 'Copyright'), ('--description', 'ImageDescription')):
        if t.get(key):
            words += [opt, str(t[key])]
    for preset in ('Web', 'HDR'):
        jobs2.append(dev(MINE, run / 'master.tiff', run / 'result.strehl-edits.json',
                         S / 'b2' / ('%s-%s.avif' % (pic, preset)), '--export-presets', PRESETS, '--preset', preset,
                         '--date-time', date, '--seed-ground-key', '--side-files', *words))
g_m, g_r = LANE_IN / 'ggs' / 'master.tiff', LANE_IN / 'ggs' / 'result.strehl-edits.json'
jobs2.append(dev(MINE, g_m, g_r, S / 'b2' / 'ggs-Print.tiff', '--export-presets', PRESETS, '--preset', 'Print'))
jobs2.append(dev(MINE, g_m, g_r, S / 'b2' / 'ggs-old-p3.tiff', '--color-space', 'display-p3'))
(S / 'jobs-b2.json').write_text(json.dumps({'name': 'acceptance', 'jobs': jobs2}, indent=1), encoding='utf-8')
print(len(jobs1), len(jobs2), 'jobs written')
