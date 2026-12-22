"""qf-unionnoise: the sensor's fixed pattern in dark four-shot groups, put together and filtered exactly as speckle.py does it.

    python -B darkgroup.py read <places.json> <out.npz> <seconds> <groups> [<folder with dark stacks> ...]
    python -B darkgroup.py say  <places.json> <dark.npz> <speckle.npz | -> <out.json>

`read`: the dark groups of that exposure (night 11 if no folder is given), cut at the beetle places' own sensor windows and at a grid.
`say`:  the covariance of two dark groups at offset zero is the pattern; the variance less that is one group's noise. DN.
        Then the beetle's groups at the same windows: how much of the mean dark pattern is in them (a regression), and what share of the
        light that makes. Null: the dark window of another place. Control: 0.3 DN of white dots per site planted in every dark frame."""
import json
import pathlib
import sys

import numpy as np

sys.dont_write_bytecode = True
import speckle as s

N11 = pathlib.Path(r'C:\strehl-scratch\impl\rig\caps\night11')


def dark_groups(seconds, folders):
    dirs = [pathlib.Path(f) for f in folders] or [N11 / 'D', N11 / 'D-early']
    for top in dirs:
        for d in sorted(p for p in top.iterdir() if (p / 'events.jsonl').exists()):
            last = None
            for line in open(d / 'events.jsonl', encoding='utf-8'):
                e = json.loads(line)
                x = e['data']
                if e['event'] == 'capture_intent':
                    last = x.get('camera_status', {}).get('properties', {}).get('ShutterSpeed', {}).get('value') or last
                if e['event'] == 'capture_buffered':
                    v = (x.get('exposure') or {}).get('shutter') or last
                    if abs((v >> 16) / (v & 0xffff) - seconds) < .02 * seconds:
                        yield d, [f['name'] for f in sorted(x['response']['files'], key=lambda f: f['member_index'])]


def windows(places):
    B = json.load(open(places))
    maps = {p: s.placements(s.ROOT / 'maps' / (p + '.warpmap.txt')) for p in s.PASS}
    w = [s.window(b, maps) for b in B]
    return B, w, w + [(x, y) for y in range(300, s.H - 700, 900) for x in range(300, s.W - 700, 900)]


def read(places, out, seconds, n, *folders):
    B, _, w = windows(places)
    keep = {}
    for i, (d, names) in zip(range(int(n)), dark_groups(float(seconds), folders)):
        for m, name in enumerate(names):
            a = s.decode(d, name)
            for j, (x, y) in enumerate(w):
                keep['%d_%d_%d' % (i, j, m)] = a[y - 2:y + s.WIN + 2, x - 2:x + s.WIN + 2].copy()
        print(i, d.name, flush=True)
    np.savez(out, **keep)


def ready(v, clip):
    """speckle.ready with the light left out: DN."""
    return s.ready(v - np.median(v) + 100., clip)


def say(places, npz, beetle, out):
    B, own, w = windows(places)
    D = np.load(npz)
    G = 1 + max(int(k.split('_')[0]) for k in D.files)
    rng = np.random.default_rng(3)
    res = {'groups': G, 'windows': len(w)}
    for clip in (3, 0):
        name = 'held within 3 sigma' if clip else 'as it is'
        for arm in ('real', '0.3 DN of dots planted'):
            fix, tot, nul = [], [], []
            M = []
            for j, (x, y) in enumerate(w):
                site = .3 * rng.standard_normal((s.WIN + 4, s.WIN + 4)) if arm != 'real' else 0
                g = [ready(s.group([D['%d_%d_%d' % (i, j, m)].astype(np.float64) + site for m in range(4)], x, y), clip) for i in range(G)]
                S = sum(g)
                q = sum((v * v).mean() for v in g)
                fix.append(((S * S).mean() - q) / (G * (G - 1)))
                tot.append(q / G)
                nul.append(np.mean([(g[i] * np.roll(g[i - 1], (11, 7), (0, 1))).mean() for i in range(G)]))
                M.append(S / G)
            fix, tot = np.array(fix), np.array(tot)
            r = {'pattern, DN': s.root(fix.mean()), 'pattern variance': round(float(fix.mean()), 4), 'its error': round(float(fix.std() / len(fix) ** .5), 4),
                 'one group noise, DN': s.root((tot - fix).mean()), 'null variance': round(float(np.mean(nul)), 5)}
            res.setdefault(name, {})[arm] = r
            print(name, '|', arm, '|', r)
            if arm == 'real' and beetle != '-':
                E = np.load(beetle)
                for p in s.PASS:
                    num, den, nn, lev, one = [], [], [], [], []
                    for i, b in enumerate(B):
                        x, y = own[i]
                        for k in (b['plane'] - 1, b['plane'], b['plane'] + 1):
                            v = s.group([E['%s_%d_%d_%d' % (p, i, k, m)].astype(np.float64) for m in range(4)], x, y)
                            L = float(np.median(v))
                            u = s.ready(v, clip) * L / 100                                                       # DN
                            num.append((u * M[i]).mean())
                            nn.append((u * M[(i + 1) % len(B)]).mean())
                            den.append(fix[i])
                            lev.append(L)
                            one.append((u * u).mean())
                    beta = np.sum(num) / np.sum(den)
                    err = np.std(num) * len(num) ** .5 / np.sum(den)
                    share = 100 * np.mean([beta ** 2 * f / L ** 2 for f, L in zip(den, lev)]) ** .5
                    r = {'share of the dark pattern present': round(float(beta), 3), 'error': round(float(err), 3),
                         'null': round(float(np.sum(nn) / np.sum(den)), 3), 'dark pattern, % of the light': round(float(share), 3),
                         'level, DN, median': round(float(np.median(lev)), 1), 'group, % of the light': round(float(100 * np.mean([o / L ** 2 for o, L in zip(one, lev)]) ** .5), 2)}
                    res[name]['beetle ' + p] = r
                    print(name, '| beetle', p, '|', r)
    json.dump(res, open(out, 'w', newline='\n'), indent=1)


if __name__ == '__main__':
    {'read': read, 'say': say}[sys.argv[1]](*sys.argv[2:])
