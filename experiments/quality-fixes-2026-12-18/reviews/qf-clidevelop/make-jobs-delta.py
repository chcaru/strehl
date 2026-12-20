"""Delta review of qf-clidevelop (fb8c0703b): write the job file for batch.py.

    python -I make-jobs-delta.py <scratch dir>

With this reviewer's build of fb8c0703b (`bin/strehl-review-fb8c0703b.exe`):
- the dragonfly's and the glitter weevil's published Web and HDR files again (as make-jobs.py, batch 2);
- default identity: the scarab PNG and the butterfly HDR at speed 10 without any new option (main's bytes are
  in tables/identity-runs.json);
- `--without-side-files`: the scarab's edits copied as result.strehl-edits.json into a scratch folder beside a
  dots file and a Relief file; must give main's scarab PNG;
- the dragonfly's Web preset from a presets copy whose Web preset carries a hand-written "gain_map": true,
  once with STREHL_GAIN_MAP unset and once with it `off`; both must give the published Web file.
"""
import copy
import json
import pathlib
import shutil
import subprocess
import sys

S = pathlib.Path(sys.argv[1])
EXE = str(S / 'bin' / 'strehl-review-fb8c0703b.exe')
LANE_IN = pathlib.Path(r'C:\strehl-scratch\impl\qf-clidevelop\inputs')
PRESETS = S / 'settings-copy' / 'export-presets.json'
PUB = pathlib.Path(r'D:\edited\macro\insects')
RUNS = {'dfly': (pathlib.Path(r'C:\Users\chris\Pictures\Strehl\strehl-1797718986535-79188-0'),
                 'dragonfly-result-Web (2).avif'),
        'gw': (pathlib.Path(r'C:\Users\chris\Pictures\Strehl\strehl-1797683000194-2892-1'),
               'glitter-weevil-result-Web (5).avif')}
OUT = S / 'b3'
OUT.mkdir(exist_ok=True)


def tags(path):
    r = subprocess.run(['exiftool', '-j', '-Artist', '-Copyright', '-ImageDescription', '-ModifyDate', str(path)],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)[0]


def dev(master, recipe, out, *extra, env=None):
    job = {'exe': EXE, 'out': str(out), 'args': ['develop', str(master), '--recipe', str(recipe), '--out', str(out),
                                                *extra]}
    if env:
        job['env'] = env
    return job


gm = json.loads(PRESETS.read_text(encoding='utf-8'))
copy_gm = copy.deepcopy(gm)
next(p for p in copy_gm['presets'] if p['name'] == 'Web')['output']['settings']['gain_map'] = True
GM_PRESETS = S / 'settings-copy' / 'export-presets-gain-map-field.json'
GM_PRESETS.write_text(json.dumps(copy_gm, indent=1), encoding='utf-8')

side = S / 'side'
side.mkdir(exist_ok=True)
shutil.copyfile(LANE_IN / 'ggs' / 'result.strehl-edits.json', side / 'result.strehl-edits.json')
(side / 'result.strehl-ground-spots.json').write_text('{}', encoding='utf-8')
(side / 'result.strehl-relief.json').write_text(json.dumps({'format': 1, 'relief': 0.5}), encoding='utf-8')

jobs = []
words_by = {}
for pic, (run, web) in RUNS.items():
    t = tags(PUB / web)
    date = t['ModifyDate'].replace(':', '-', 2).replace(' ', 'T')
    words = []
    for opt, key in (('--artist', 'Artist'), ('--copyright', 'Copyright'), ('--description', 'ImageDescription')):
        if t.get(key):
            words += [opt, str(t[key])]
    words_by[pic] = (run, date, words)
    for preset in ('Web', 'HDR'):
        jobs.append(dev(run / 'master.tiff', run / 'result.strehl-edits.json', OUT / ('%s-%s.avif' % (pic, preset)),
                        '--export-presets', str(PRESETS), '--preset', preset, '--date-time', date,
                        '--seed-ground-key', '--side-files', *words))
jobs.append(dev(LANE_IN / 'ggs' / 'master.tiff', LANE_IN / 'ggs' / 'result.strehl-edits.json', OUT / 'ggs.png'))
jobs.append(dev(LANE_IN / 'bfly' / 'master.tiff', LANE_IN / 'bfly' / 'result.strehl-edits.json',
                OUT / 'bfly-hdr10.avif', '--hdr', '--speed', '10'))
jobs.append(dev(LANE_IN / 'ggs' / 'master.tiff', side / 'result.strehl-edits.json', OUT / 'ggs-without-side.png',
                '--without-side-files'))
run, date, words = words_by['dfly']
for tag, env in (('unset', None), ('switch-off', {'STREHL_GAIN_MAP': 'off'})):
    jobs.append(dev(run / 'master.tiff', run / 'result.strehl-edits.json', OUT / ('dfly-Web-gmfield-%s.avif' % tag),
                    '--export-presets', str(GM_PRESETS), '--preset', 'Web', '--date-time', date,
                    '--seed-ground-key', '--side-files', *words, env=env))
(S / 'jobs-b3.json').write_text(json.dumps({'name': 'delta', 'jobs': jobs}, indent=1), encoding='utf-8')
print(len(jobs), 'jobs written')
