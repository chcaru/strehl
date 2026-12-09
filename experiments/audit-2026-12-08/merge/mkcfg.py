"""Build bt.py / halo.py configs from a subject's tiles and whatever renders exist.

  python mkcfg.py <subject> <out.json> [arm ...]

Arms are out/<subject>-<arm>/master.tiff (def first, the ref); planes out/<subject>-p<k>/master.tiff
(rendered through the stack's own map, mkmap.py) for the tiles file's planes. Only renders whose sha256.txt says exit 0 are used.
"""
import json
import pathlib
import sys

O = pathlib.Path('C:/strehl-scratch/sw/audit-merge/out')
subj, out = sys.argv[1], sys.argv[2]
arms = ['def'] + [a for a in sys.argv[3:] if a != 'def']
tl = json.load(open(f'C:/strehl-scratch/sw/audit-merge/{subj}-tiles.json'))


def ok(tag):
    s = O / tag / 'sha256.txt'
    return s.exists() and 'exit 0' in s.read_text() and (O / tag / 'master.tiff').exists()


cfg = {'ref': 'def', 'T': tl['T'], 'pairs': tl['pairs'],
       'masters': {a: str(O / f'{subj}-{a}' / 'master.tiff') for a in arms if ok(f'{subj}-{a}')},
       'frames_native': True,
       'frames': {str(k): str(O / f'{subj}-p{k}' / 'master.tiff') for k in tl['planes'] if ok(f'{subj}-p{k}')},
       'tiles': tl['tiles'], 'ground': tl['ground']}
missing = [a for a in arms if a not in cfg['masters']] + [f'p{k}' for k in tl['planes'] if str(k) not in cfg['frames']]
json.dump(cfg, open(out, 'w'), indent=1)
print('arms', list(cfg['masters']), 'frames', list(cfg['frames']), 'missing', missing)
