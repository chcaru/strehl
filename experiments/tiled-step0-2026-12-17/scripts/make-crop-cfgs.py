"""Lane step0-analysis: write the crop configs from the main reading's fitted similarity.

    python -I make-crop-cfgs.py <main detail out.json> <out dir>
"""
import json
import pathlib
import sys

R = 'C:/strehl-scratch/impl/step0-analysis/render/'
main = json.loads(pathlib.Path(sys.argv[1]).read_text())
out = pathlib.Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)


def side(tag, label, depth=True):
    d = {'master': R + tag + '/master.tiff', 'photo': R + tag + '/result.tiff', 'label': label}
    if depth:
        d.update(depth=R + tag + '/result.depth.tif', depth_json=R + tag + '/result.depth.json')
    return d


tile = {'name': 'tile-vs-1x', 'size': 384, 'places': {'detail-both': 2, 'detail-ref': 2, 'glint': 1},
        'ref': side('T-full', 'close-up 2.83x f/8, native'),
        'others': [dict(side('F1-full', '1x f/8 (F1), enlarged %.2fx Lanczos' % main['registration']['m']),
                        M_ref_to_this=main['M_close_to_wide'])]}
(out / 'crops-tile.json').write_text(json.dumps(tile, indent=1))
single = {'name': 'four-vs-single', 'size': 384, 'places': {'detail-both': 2, 'detail-ref': 0, 'glint': 1},
          'ref': side('W-base', 'four-shot 4 x 2.5 s, base only'),
          'others': [dict(side('S-base', 'single shot 10 s, base only', depth=False), M_ref_to_this=None)]}
(out / 'crops-single.json').write_text(json.dumps(single, indent=1))
print('written', out)
