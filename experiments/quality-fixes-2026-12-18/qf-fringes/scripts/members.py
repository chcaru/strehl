"""qf-fringes stage 2: the four shots of a group against each other, per colour, from independently decoded RAWs.
python -I members.py <name> <result.four-shot-groups.json> <plane,...>
Each colour is interpolated from its own sites only; where member k's picture lies against member 1's, tile by tile, is
compared with the position the engine wrote down. If red moved differently from green between shots, or the engine had the
wrong position or order, it would show here."""
import json, sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent))
import numpy as np, fr, raws
G = {g['plane']: g for g in json.load(open(sys.argv[2]))['groups']}
for p in map(int, sys.argv[3].split(',')):
    g = G[p]; m = [raws.own(raws.raw(f)) for f in raws.follow(g['member1'])]
    for q in g['members']:
        a = m[q['member'] - 1]; L = []
        for c in range(3):
            t = np.dstack([a[..., c], m[0][..., c], a[..., c]])      # fr.tiles reads channel 0 against channel 1
            t = fr.tiles(t); t = t[t[:, 3] >= np.percentile(t[:, 3], 50)]; ok = t[:, 7] > 0; d = t[ok, 4:6]
            L.append('%s (%+.3f, %+.3f) spread %.3f on %d' % ('RGB'[c], *np.median(d, 0), np.median(np.hypot(*(d - np.median(d, 0)).T)), ok.sum()) if ok.sum() > 5 else 'RGB'[c] + ' too few')
        print('%s plane %d member %d: engine (%+.3f, %+.3f); read %s' % (sys.argv[1], p, q['member'], *q['position'], '; '.join(L)), flush=True)
