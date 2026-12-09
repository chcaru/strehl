"""Configs for bt.py (audit merge lane) and seam.py from the audit's tile choice (placement lane).

  python mkcfg.py <subj> <ref tag> <out prefix> <arm tag>...

Tiles: experiments/audit-2026-12-08/merge/results/<subj>-tiles.json (depth-pure subject tiles per focus
pair, and dark ground tiles). Frames: out/<subj>-p<k> single planes (singles-run.sh). Writes
<prefix>-bt.json (subject and ground tiles) and <prefix>-seam.json.
"""
import json
import pathlib
import sys

O = pathlib.Path('C:/strehl-scratch/sw/placement/out')
A = pathlib.Path(__file__).resolve().parents[2] / 'audit-2026-12-08/merge/results'
subj, ref, prefix, *arms = sys.argv[1:]
t = json.load(open(A / f'{subj}-tiles.json'))
frames = {str(k): str(O / f'{subj}-p{k}' / 'master.tiff') for k in t['planes'] if (O / f'{subj}-p{k}' / 'master.tiff').exists()}
missing = [k for k in t['planes'] if str(k) not in frames]
if missing:
    print('missing single planes', missing)
masters = {a: str(O / a / 'master.tiff') for a in [ref] + [a for a in arms if a != ref]}
base = {'masters': masters, 'ref': ref, 'frames': frames, 'T': t['T']}
json.dump({**base, 'tiles': t['tiles'], 'ground': t['ground']}, open(f'{prefix}-bt.json', 'w'), indent=1)
json.dump({'ref': ref, 'arms': list(masters), 'frames': {k: f'{subj}-p{k}' for k in frames},
           'tiles': t['tiles'], 'T': t['T']}, open(f'{prefix}-seam.json', 'w'), indent=1)
print(len(t['tiles']), 'subject tiles,', len(t['ground']), 'ground tiles,', len(frames), 'planes')
