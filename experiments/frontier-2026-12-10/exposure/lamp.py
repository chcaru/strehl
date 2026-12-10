"""The lamp's brightness over time from a series of identical single RAWs of a smooth field.

  python lamp.py <tag> [<tag> ...]

Per frame: the mean of every CFA plane over the lit part of the field (plane mean over sites whose level in
the first frame exceeds 200 DN), relative to the series median; the top-half over bottom-half and left over
right ratios against the first frame; R/G and B/G. Times from the capture's events.jsonl. Prints the
series and its statistics; writes results/<tag>-lamp.json.
"""
import json
import multiprocessing as mp
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'rig'))
import measure as M  # noqa: E402

CAPS = pathlib.Path('C:/strehl-scratch/frontier/rig/captures.json')


def one(args):
    folder, name = args
    c = M.load(folder, name)['cfa']
    small = {k: v[:3168 // 8 * 8, :4752 // 8 * 8].reshape(3168 // 8, 8, 4752 // 8, 8).mean((1, 3))
             for k, v in (('R', c[0::2, 0::2]), ('G1', c[0::2, 1::2]), ('G2', c[1::2, 0::2]), ('B', c[1::2, 1::2]))}
    return name, small


def main(tag):
    row = [r for r in json.loads(CAPS.read_text())['captures'] if r['tag'] == tag][0]
    fr = M.frames_of(row['folder'])
    with mp.Pool(6) as pool:
        res = pool.map(one, [(row['folder'], f[1]) for f in fr])
    t = np.array([f[5] for f in fr], float) / 1000.0
    t -= t[0]
    first = res[0][1]
    lit = first['G1'] > 200
    H, W = lit.shape
    out = {'tag': tag, 'seconds': t.tolist(), 'frames': []}
    g = []
    for name, s in res:
        lv = {k: float(v[lit].mean()) for k, v in s.items()}
        r = s['G1'] / np.maximum(first['G1'], 1e-6)
        top = float(np.median(r[:H // 2][lit[:H // 2]]))
        bot = float(np.median(r[H // 2:][lit[H // 2:]]))
        left = float(np.median(r[:, :W // 2][lit[:, :W // 2]]))
        right = float(np.median(r[:, W // 2:][lit[:, W // 2:]]))
        out['frames'].append({'name': name, **lv, 'top_over_bottom': top / bot, 'left_over_right': left / right})
        g.append([lv['G1'], lv['R'] / lv['G1'], lv['B'] / lv['G1'], top / bot, left / right])
    g = np.array(g)
    rel = g[:, 0] / np.median(g[:, 0])
    d = np.diff(rel)
    out['stats'] = {'rel_rms': float(rel.std()), 'rel_min': float(rel.min()), 'rel_max': float(rel.max()),
                    'step_rms': float(d.std()), 'step_max': float(np.abs(d).max()),
                    'lag1_autocorr': float(np.corrcoef(rel[:-1], rel[1:])[0, 1]),
                    'rg_rel_rms': float((g[:, 1] / np.median(g[:, 1])).std()),
                    'bg_rel_rms': float((g[:, 2] / np.median(g[:, 2])).std()),
                    'rg_vs_level_slope': float(np.polyfit(rel, g[:, 1] / np.median(g[:, 1]), 1)[0]),
                    'bg_vs_level_slope': float(np.polyfit(rel, g[:, 2] / np.median(g[:, 2]), 1)[0]),
                    'top_bottom_rms': float(g[:, 3].std()), 'left_right_rms': float(g[:, 4].std())}
    (HERE / 'results' / (tag + '-lamp.json')).write_text(json.dumps(out, indent=1))
    print(tag, len(rel), 'frames over %.0f s' % t[-1])
    print(' level / median:', ' '.join('%.3f' % v for v in rel))
    print(' stats:', json.dumps({k: round(v, 5) for k, v in out['stats'].items()}))


if __name__ == '__main__':
    for tg in sys.argv[1:]:
        main(tg)
