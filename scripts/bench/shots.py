"""A few whole shots of a stack, read by the engine and made small: what `peek` looks at. No call lives here.

The engine alone opens the folder (`strehl probe`, `strehl shots`). Nothing here lists it, and no message names it: a
folder of captures often tells a day and a place. No placement is needed: every shot is taken as the sensor has it.
"""
import json
import pathlib
import re
import shutil
import tempfile

import numpy as np

from .pins import Later
from . import _environment, _run

nd = Later('scipy.ndimage')

WIDE = 594                          # cells along the longer side, about; one cell is 16 sensor pixels of 9504


class Shots:
    """`light` [shot, i, j, red green blue], counts above black, one value a cell, upright. `detail` [shot, i, j]: fine
    detail in green over what the sensor's noise alone would show, about 0.55 where there is nothing. `burnt` [shot, i, j]: the
    share of a cell's samples at the sensor's white. `numbers`: which plane of the stack each is, of `planes`. `cell`: its
    side in pixels. `size`: width and height of the upright picture. `white`: counts above black where the sensor
    ends. `wb`: what turns its colours into a white card's."""

    def __init__(self, light, detail, burnt, numbers, planes, cell, size, white, wb):
        self.light, self.detail, self.burnt, self.numbers, self.planes = light, detail, burnt, numbers, planes
        self.cell, self.size, self.white, self.wb = cell, size, white, wb


def _map(wide, high, frames, digest):
    """A placement that lays every shot where it is, for a stack that nobody has placed."""
    one, none = '3ff0000000000000', '0' * 16
    rows = [f'{k} placed {one} {none} {none} {none}' for k in range(frames)]
    return '\n'.join(['strehl-warpmap 1', 'stack-name shots', f'stack-digest {digest}', f'frames {frames}',
                      f'plane {wide // 2}x{high // 2}', 'reference 0', 'strategy none', 'resampler catmull-rom',
                      'heldout-px none', 'cycle-floor-px none', 'note every shot where the sensor has it', *rows,
                      f'end {frames}', ''])


def read(folder, count, program, *, turn=1, planes=None):
    """`count` shots spread evenly over the stack's planes, or those named in `planes`. The first shot of each plane."""
    folder = pathlib.Path(folder)
    work = pathlib.Path(tempfile.mkdtemp(prefix='peek-'))
    env = _environment(work, {'STREHL_DECODE_THREADS': '4'})

    def ask(*words):
        try:
            return _run([program, *words], env, work / 'log.txt')
        except RuntimeError as why:
            text = str(why).replace(str(work), '...').replace(f'"{folder.name}"', 'this stack')
            for name in (str(folder), str(folder.resolve()), folder.as_posix()):
                text = text.replace(name, 'the folder of the shots')
            if re.search(r'\d', folder.name):
                text = text.replace(folder.name, 'the folder of the shots')
            raise RuntimeError(text) from None
    try:
        about = ask('probe', folder, '--limit', '1')
        found = re.search(r'^active area\s*: (\d+) x (\d+)', about, re.M)
        if not found:
            raise ValueError('the engine could read no shot there')
        wide, high = int(found[1]), int(found[2])
        whole = ['--at', f'0,0,{wide},{high}', '--map', work / 'map.txt', '--out', work / 'cut']
        # The engine knows a stack by a number and by its count of planes. Asked with a wrong one it says the right one.
        (work / 'map.txt').write_text(_map(wide, high, 1, '0' * 16))
        for four in ('remosaic', 'off'):                # four shots a plane, or one
            env['STREHL_PIXEL_SHIFT'] = four
            try:
                ask('shots', folder, *whole, '--planes', '0')
            except RuntimeError as why:
                told = re.search(r'applied to .*\(digest ([0-9a-f]{16}), (\d+) frames\)', str(why))
                if told:
                    break
                refused = why
        else:
            raise refused
        frames = int(told[2])
        (work / 'map.txt').write_text(_map(wide, high, frames, told[1]))
        if planes is None:
            planes = sorted({int(round(v)) for v in np.linspace(0, frames - 1, min(count, frames))})
        ask('shots', folder, *whole, '--planes', ','.join(map(str, planes)))
        note = json.loads((work / 'cut/shots.json').read_text())
        data = np.memmap(work / 'cut/shots.u16', '<u2', 'r')
        cell = 2 * max(2, round(max(wide, high) / WIDE / 2))
        out = [_small(data[s['at']:s['at'] + wide * high].reshape(high, wide), note, cell, turn) for s in note['shots']]
        del data
    finally:
        shutil.rmtree(work, ignore_errors=True)
    light, detail, burnt = (np.array([o[k] for o in out]) for k in range(3))
    size = (high, wide) if turn % 2 else (wide, high)
    wb = np.array(note['wb'][:3], np.float32) / note['wb'][1]
    return Shots(light, detail, burnt, [s['plane'] for s in note['shots']], frames, cell, size,
                 note['white'] - note['black'], wb)


def _mean(a, n):
    h, w = a.shape[0] // n, a.shape[1] // n
    return a[:h * n, :w * n].reshape(h, n, w, n).mean((1, 3), dtype=np.float32)


def _small(raw, note, cell, turn):
    """One shot, a value a cell: its light, its fine detail against the sensor's noise, and how much of it is burnt."""
    black, n = note['black'], cell // 2
    r, g, h, b = (raw[y::2, x::2].astype(np.float32) - black for y, x in ((0, 0), (0, 1), (1, 0), (1, 1)))
    burnt = _mean((np.maximum(np.maximum(r, b), np.maximum(g, h)) >= .98 * (note['white'] - black)).astype(np.float32), n)
    g = (g + h) / 2
    dark, slope = np.mean(np.array(note['noise'])[[1, 3]], 0) / 2       # of the mean of two green samples
    spread = np.sqrt(dark + slope * np.maximum(nd.gaussian_filter(g, 8), 0))
    detail = np.abs(nd.gaussian_filter(g, .7) - nd.gaussian_filter(g, 2.5)) / spread
    light = np.stack([_mean(v, n) for v in (r, g, b)], -1)
    return tuple(np.rot90(v, turn) for v in (light, _mean(detail, n), burnt))
