"""Build a config for the audit's merge/bt.py from this lane's renders (gather lane, fix round 2026-12-09).

  python btcfg.py <subject> <out.json> <ref arm> [arm ...]

Masters are out/<subject>-<arm>/master.tiff; planes out/<subject>-p<k>/master.tiff (single planes
through the stack's own map, Catmull-Rom, the audit's cover map); tiles, pairs and ground from the
audit's results/<subject>-tiles.json. Only renders whose sha256.txt says exit 0 are used.
"""
import json
import pathlib
import sys

O = pathlib.Path('C:/strehl-scratch/sw/fix2-gather/out')
AUDIT = pathlib.Path(__file__).resolve().parents[2] / 'audit-2026-12-08' / 'merge' / 'results'
subj, out, ref = sys.argv[1], sys.argv[2], sys.argv[3]
arms = [ref] + [a for a in sys.argv[4:] if a != ref]
tl = json.load(open(AUDIT / f'{subj}-tiles.json'))


def ok(tag):
    s = O / tag / 'sha256.txt'
    return s.exists() and 'exit 0' in s.read_text() and (O / tag / 'master.tiff').exists()


cfg = {'ref': ref, 'T': tl['T'], 'pairs': tl['pairs'],
       'masters': {a: str(O / f'{subj}-{a}' / 'master.tiff') for a in arms if ok(f'{subj}-{a}')},
       'frames_native': True,
       'frames': {str(k): str(O / f'{subj}-p{k}' / 'master.tiff') for k in tl['planes'] if ok(f'{subj}-p{k}')},
       'tiles': tl['tiles'], 'ground': tl['ground']}
missing = [a for a in arms if a not in cfg['masters']] + [f'p{k}' for k in tl['planes'] if str(k) not in cfg['frames']]
json.dump(cfg, open(out, 'w'), indent=1)
print('arms', list(cfg['masters']), 'frames', list(cfg['frames']), 'missing', missing)
