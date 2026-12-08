"""Plan lane, round of 2026-12-08: what keeping a fused highlight companion would weigh on disk.

  python companion-size.py <dump dir> [<dump dir> ...]

Each dump dir holds what `bench_ladder_steps` writes under STREHL_FUSION_BENCH_DUMP: the fused
companion's four members' active areas (m1.u16 .. m4.u16, u16 little-endian), mask.u8 (one byte
per 16-photosite tile: 1 where a base group using the companion is at or above the ramp,
dilated one tile) and dims.json. For each dump it prints, per companion (four members):

- raw bytes of the whole active area, and of the masked tiles only;
- deflate (zlib level 6) of each, on the samples as stored and after a same-colour horizontal
  delta (sample minus the one two columns left, mod 2^16), the simplest predictor a raw codec
  uses;

and the masked fraction. Nothing is written.
"""
import json
import pathlib
import sys
import zlib

import numpy as np


def deflate(a):
    return len(zlib.compress(a.tobytes(), 6))


def delta(a):
    d = a.astype(np.int32)
    d[:, 2:] -= a[:, :-2].astype(np.int32)
    return (d & 0xFFFF).astype(np.uint16)


for arg in sys.argv[1:]:
    root = pathlib.Path(arg)
    dims = json.loads((root / 'dims.json').read_text())
    aw, ah, tile, tw, th = dims['aw'], dims['ah'], dims['tile'], dims['tw'], dims['th']
    mask = np.frombuffer((root / 'mask.u8').read_bytes(), dtype=np.uint8).reshape(th, tw).astype(bool)
    tot = {'raw': 0, 'raw_masked': 0, 'deflate': 0, 'deflate_delta': 0, 'deflate_masked': 0,
           'deflate_delta_masked': 0}
    members = sorted(root.glob('m*.u16'))
    for m in members:
        a = np.frombuffer(m.read_bytes(), dtype='<u2').reshape(ah, aw)
        tot['raw'] += a.nbytes
        tot['deflate'] += deflate(a)
        tot['deflate_delta'] += deflate(delta(a))
        # Masked tiles, row strips of tiles concatenated (tile rows kept whole within a strip).
        pad = np.zeros((th * tile, tw * tile), dtype=np.uint16)
        pad[:ah, :aw] = a
        tiles = pad.reshape(th, tile, tw, tile).transpose(0, 2, 1, 3)[mask]  # n x tile x tile
        strip = tiles.transpose(1, 0, 2).reshape(tile, -1)
        tot['raw_masked'] += tiles.nbytes
        tot['deflate_masked'] += deflate(strip)
        tot['deflate_delta_masked'] += deflate(delta(strip))
    print(json.dumps({'dump': str(root), 'members': len(members), 'users': dims['users'],
                      'scale': dims['scale'], 'masked_tile_fraction': round(float(mask.mean()), 4),
                      **{k: v for k, v in tot.items()}}))
