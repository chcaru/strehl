"""qf-restack: write README.txt in each subject's folder under C:/strehl-scratch/impl/restack/ from the ledger's
facts (paths, sizes, hashes). Plain text for the owner.

    python -I readme.py
"""
import datetime
import hashlib
import json
import pathlib

R = pathlib.Path('C:/strehl-scratch/impl/restack')
W = pathlib.Path('C:/strehl-scratch/impl/qf-restack')
PUB = pathlib.Path(r'D:\edited\macro\insects')
PICS = pathlib.Path(r'C:\Users\chris\Pictures\Strehl')
BUILD = 'desktop-0af176782e80c7dc (candidate 20, C:\\strehl-scratch\\impl\\integration\\c20\\package\\strehl-cli.exe)'


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 24), b''):
            h.update(c)
    return h.hexdigest()


def when(p):
    return datetime.datetime.fromtimestamp(p.stat().st_mtime).strftime('%Y-%m-%d %H:%M')


def stack_facts(tag):
    j = W / 'work' / tag / 'stack.json'
    if not j.exists():
        return None
    d = json.loads(j.read_text())
    groups = [g for g in d['groups'] if g.startswith('four-shot groups:')]
    return d, groups[-1] if groups else ''


SUBJECTS = [
    # folder, file, published name, owner run, recipe tag, speed, stack tag (None: the owner's master), note
    ('green-gold-scarab', 'green-gold-scarab-result-HDR-c20.avif', 'green-gold-scarab-result-HDR.avif',
     'strehl-1796517716087-30520-0', 'ggs', 2, 'ggs', 'Re-stacked from the capture of 2026-12-05. Zipper and black pits gone. Still there: the pink-violet patch '
     'inside the white specular near x 4849, y 4809, and a ground that is not black (the recipe has no key).'),
    ('green-gold-scarab/ladder', 'green-gold-scarab-ladder-result-HDR-c20.avif', 'green-gold-scarab-result-HDR.avif',
     'strehl-1796517716087-30520-0', 'ggs', 2, 'ggs-ladder',
     'Second arm: the ladder capture of 2026-12-06 (one more, shorter highlight rung), never stacked in the library, '
     'developed with the published picture\'s recipe. Another capture of the same subject and framing: not the '
     'same photograph. The pink patch inside the white is gone. WORSE here: a band of bright green speckle along '
     'the edge of the white stripe near x 5400-5600, y 4740-4990, and beside the leg near x 5250, y 4620.'),
    ('green-scarab', 'green-scarab-result-HDR-2-c20.avif', 'green-scarab-result-HDR-2.avif',
     'strehl-1796501579584-8236-0', 'gs', 0, 'gs', 'Re-stacked. Also stands in for the older green-scarab-result-HDR.avif '
     '(2026-12-02, the same capture).'),
    ('glitter-weevil', 'glitter-weevil-result-HDR-3-c20.avif', 'glitter-weevil-result-HDR (3).avif',
     'strehl-1796502948836-8236-1', 'gw', 0, 'gw', 'Re-stacked. The earlier weevil files HDR and HDR (2) are other '
     'runs (HDR (2) another capture) and were not redone.'),
    ('dragonfly', 'dragonfly-result-HDR-c20.avif', 'dragonfly-result-HDR.avif',
     'strehl-1795715293316-42828-0', 'dfly', 0, 'dfly', 'Re-stacked.'),
    ('butterfly', 'butterfly-result-HDR-2-c20.avif', 'butterfly-result-HDR-2.avif',
     'strehl-1796662060204-26336-0', 'bfly', 2, None, 'Exported again from the owner\'s own master (stacked on '
     '2026-12-07, after site lift); not re-stacked. The library records this file as '
     'stack-1796648455445-2293-result-HDR.avif; on disk it is butterfly-result-HDR-2.avif (same SHA-256).'),
]

for folder, fname, pubname, run, rtag, speed, stag, note in SUBJECTS:
    d = R / folder
    f = d / fname
    if not f.exists():
        print('missing', f)
        continue
    pub = PUB / pubname
    lines = ['Strehl re-stack and export of 2026-12-19 (lane qf-restack). Nothing here replaces any file: look first.',
             '', note, '',
             'Fresh file: %s' % fname,
             '  %d bytes, SHA-256 %s' % (f.stat().st_size, sha(f)),
             'Stands in for: %s' % pub,
             '  written %s, %d bytes' % (when(pub), pub.stat().st_size), '']
    if stag:
        sf = stack_facts(stag)
        dd, groups = sf
        lines += ['Stack: %s' % dd['capture'],
                  '  master.tiff in this folder, SHA-256 %s' % dd['master_sha256'],
                  '  the desktop\'s four-shot render settings at their defaults (as projects.json records for the',
                  '  published run), alignment solved by the render into a private cache, exit %d.' % dd['exit'],
                  '  %s' % groups[:400],
                  '  render.log and result.four-shot-groups.json in this folder.']
    else:
        lines += ['Master: %s (the owner\'s, read only)' % (PICS / run / 'master.tiff')]
    lines += ['Recipe: %s (unchanged since %s, before the published export)' % (
        PICS / run / 'result.strehl-edits.json', when(PICS / run / 'result.strehl-edits.json')),
        'Preset: the owner\'s HDR preset as the published file was written: AVIF, Rec.2020, HDR (PQ), quality',
        '  100, speed %d, full size 9504 x 6336.' % speed,
        '  Not written: the artist and copyright tags (the command line does not write them), and the Web',
        '  size (2546 px, Mitchell, sharpening 0.5 / 0.8 px / 0.016: only the desktop\'s Export makes it).',
        'Build: %s' % BUILD,
        'Command: strehl-cli develop <master> --recipe <recipe> --hdr --color-space rec2020 --quality 100 '
        '--speed %d --out <file>' % speed, '']
    (d / 'README.txt').write_text('\n'.join(lines), encoding='utf-8')
    print('wrote', d / 'README.txt')
