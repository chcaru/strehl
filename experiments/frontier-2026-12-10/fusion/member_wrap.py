"""Fusion lane, 3.9: the closing tables (arms on the same groups, the two assemblies on the same RAWs,
the gate's verdict against the RAW-side member positions). Reads what member.py and memberraw.py left."""
import json
import pathlib
import re
import sys

import numpy as np

import member as mb

HERE = pathlib.Path(__file__).resolve().parent
RES = HERE / 'results'
SCR = pathlib.Path('C:/strehl-scratch/frontier/fusion')


def classes(name):
    d = json.load(open(RES / name))
    g = d['channels']['G']
    out = {}
    for c in g['classes']:
        if isinstance(g['classes'], dict):
            c = dict(g['classes'][c], name=c)
        out[c['name']] = c
    return out


def show_arms():
    for arm in ('def', 'resoff', 'measured'):
        cl = classes('member-sD32-%s-on.json' % arm)
        for nm, c in cl.items():
            keys = [k for k in c if k not in ('name',)]
            if arm == 'def' and nm == list(cl)[0]:
                print('class keys:', keys)
            print('sD32 %-8s %-28s n %4s  as placed %s  registered %s  shift %s' % (arm, nm, c.get('n'), mb.fz.fmt(c.get('as_placed', c.get('raw', [])), '%.2f'),
                  mb.fz.fmt(c.get('registered', c.get('reg', [])), '%.2f'), c.get('shift_rms', c.get('shift'))))


def same_raws(series, a, b, groups):
    """The two assemblies of the same group: power of arm b over arm a by band on in-focus tiles (signal transfer)
    and on flat tiles (noise transfer), and the power of their difference over arm a's flat-tile noise."""
    meta = json.load(open(RES / 'member-tiles.json'))
    tex = [t for t, k in enumerate(meta['kind']) if k == 'textured']
    flat = [t for t, k in enumerate(meta['kind']) if k == 'flat']
    acc = {k: [] for k in ('sig', 'noise', 'diff_tex', 'diff_flat')}
    for g in groups:
        A = np.load(SCR / 'member' / ('%s-%s-p%d.npy' % (series, a, g)), mmap_mode='r')
        B = np.load(SCR / 'member' / ('%s-%s-p%d.npy' % (series, b, g)), mmap_mode='r')
        def bands(img):
            return mb.band_mean(mb.power(np.asarray(img, np.float64)))
        st = sum(bands(B[t, :, :, 1]) for t in tex) / sum(bands(A[t, :, :, 1]) for t in tex)
        na = sum(bands(A[t, :, :, 1] - np.mean(A[t, :, :, 1])) for t in flat)
        nb = sum(bands(B[t, :, :, 1] - np.mean(B[t, :, :, 1])) for t in flat)
        da = sum(bands(np.asarray(B[t, :, :, 1], np.float64) - A[t, :, :, 1]) for t in tex)
        df = sum(bands(np.asarray(B[t, :, :, 1], np.float64) - A[t, :, :, 1]) for t in flat)
        # the flat noise of arm a scaled to the textured tiles' level is not needed for a ratio of ratios: report both
        acc['sig'].append(st); acc['noise'].append(nb / na); acc['diff_tex'].append(da / sum(bands(A[t, :, :, 1]) for t in tex)); acc['diff_flat'].append(df / na)
    print('%s, %s over %s on the same RAWs, groups %s, by band %s' % (series, b, a, groups, ' / '.join('%.2f-%.2f' % x for x in mb.BANDS)))
    for k, lab in (('sig', 'power on in-focus tiles'), ('noise', 'power on flat tiles'), ('diff_tex', 'difference of the two over the in-focus power'), ('diff_flat', 'difference of the two over the flat power')):
        v = np.array(acc[k])
        print('   %-48s median %s   range %s .. %s' % (lab, mb.fz.fmt(np.median(v, 0), '%.3f'), mb.fz.fmt(v.min(0), '%.3f'), mb.fz.fmt(v.max(0), '%.3f')))


def verdicts():
    rows = []
    for series, txt, arm, n in (('sB04', 'memberraw-stillB.txt', 'def', 6), ('sB10', 'memberraw-stillB.txt', 'def', 6), ('sB32', 'memberraw-stillB.txt', 'def', 6), ('sD32', 'memberraw-stillD.txt', 'def', 20)):
        lines = [l for l in open(SCR / txt, encoding='utf-8', errors='replace')]
        if series.startswith('sB'):
            blocks, cur = {}, None
            for l in lines:
                if l.startswith('=='):
                    cur = l.split()[1]
                    blocks[cur] = []
                elif l.startswith('group'):
                    blocks[cur].append(l)
            key = {'sB04': 'stack-1796898667643-8919', 'sB10': 'stack-1796898718874-8919', 'sB32': 'stack-1796898770553-8919'}[series]
            lines = blocks[key]
        G = mb.group_class(series, arm, 0, n)
        dev = []
        for k in range(n):
            m = re.findall(r'm\d \(([+-][\d.]+), ([+-][\d.]+)\)', lines[k])
            pos = np.array([[float(a), float(b)] for a, b in m])                      # (y, x) of the scene against member 1
            eng = np.round(np.stack([-pos[:, 1], -pos[:, 0]], 1)).astype(int)         # the engine's (dx, dy)
            par = {(0, 0)} | {(int(a) % 2, int(b) % 2) for a, b in eng}
            nominal = np.array([[1, 0], [1, -1], [0, -1]], float)
            dev.append(pos - nominal)
            log = ' | '.join(l.split(': ', 1)[-1].strip()[:150] for l in open(RES / 'member-logs' / ('%s-%s-p%d.txt' % (series, arm, k)), encoding='utf-8', errors='replace')
                             if re.search(r'frame %d demoted' % k, l))
            rows.append((series, k, G[k]['cls'], len(par) == 4, float(np.abs(pos - np.round(pos)).max()), log))
            print('%s %2d  engine: %-14s RAW side: offsets (dx, dy) %s cover four parities: %-5s largest sub-photosite residual %.2f   %s' % (
                series, k, G[k]['cls'], ' '.join('(%d,%d)' % tuple(e) for e in eng), len(par) == 4, rows[-1][4], log[:120]))
        dev = np.array(dev)
        print('%s: member positions against nominal, photosites rms: y %.2f, x %.2f (members 2/3/4 in y: %s)' % (series, np.sqrt((dev[..., 0] ** 2).mean()), np.sqrt((dev[..., 1] ** 2).mean()),
              mb.fz.fmt(np.sqrt((dev[..., 0] ** 2).mean(0)), '%.2f')))
    for s in ('sB04', 'sB10', 'sB32', 'sD32'):
        r = [x for x in rows if x[0] == s]
        ref = [x for x in r if x[2] != 'passed']
        print('%s: %d of %d refused by the gate; of those the RAW side finds four parities covered in %d (and residual under 0.25 photosite in %d)' % (
            s, len(ref), len(r), sum(x[3] for x in ref), sum(x[3] and x[4] < 0.25 for x in ref)))


def attribute():
    """Does a plane's share of the pair excess follow how far its members sat from whole photosites (RAW side)?
    Pair excess (registered reading - 1, 0.20-0.30 cy/px) = e_i + e_j by least squares; e_k against the group's
    member residual (rms over the three members of the distance to the nearest whole photosite, y and x)."""
    lines = [l for l in open(SCR / 'memberraw-stillD.txt', encoding='utf-8', errors='replace') if l.startswith('group')]
    res = {}
    for k, l in enumerate(lines):
        m = re.findall(r'm\d \(([+-][\d.]+), ([+-][\d.]+)\)', l)
        pos = np.array([[float(a), float(b)] for a, b in m])
        r = pos - np.round(pos)
        # the two samples of a green site come from members a diagonal apart: what the assembly must reconcile is their relative residual
        res[k] = (float(np.sqrt((r ** 2).sum(1).mean())), float(np.abs(r).max()))
    ee, rr, cc = [], [], []
    for seg in ('off', 'on'):
        d = json.load(open(RES / ('member-planes-sD32-def-%s.json' % seg)))
        ks = sorted({p['i'] for p in d['pairs']} | {p['j'] for p in d['pairs']})
        A = np.zeros((len(d['pairs']), len(ks)))
        y = np.zeros(len(d['pairs']))
        for n, p in enumerate(d['pairs']):
            A[n, ks.index(p['i'])] = A[n, ks.index(p['j'])] = 1
            y[n] = np.mean(p['reading'][2:4]) - 1
        e, *_ = np.linalg.lstsq(A, y, rcond=None)
        fit = A @ e
        print('segment %s: pair excess = e_i + e_j explains %.0f %% of the variance between pairs' % (seg, 100 * (1 - ((y - fit) ** 2).sum() / ((y - y.mean()) ** 2).sum())))
        for k, v in zip(ks, e):
            built = d['planes'][ks.index(k)]['built']
            print('   group %2d %-8s share of the excess %.2f   member residual rms %.2f, largest %.2f photosite' % (k, built, v, res[k][0], res[k][1]))
            ee.append(v); rr.append(res[k][0]); cc.append(built)
    ee, rr = np.array(ee), np.array(rr)
    ok = np.array([c == 'passed' for c in cc])
    for lab, m in (('all 20 groups', np.ones(len(ee), bool)), ('the %d gate-passed groups' % ok.sum(), ok)):
        r = np.corrcoef(rr[m], ee[m])[0, 1]
        r2 = np.corrcoef(rr[m] ** 2, ee[m])[0, 1]
        sl = np.polyfit(rr[m] ** 2, ee[m], 1)
        rng = np.random.default_rng(3)
        null = [abs(np.corrcoef(rng.permutation(rr[m]) ** 2, ee[m])[0, 1]) for _ in range(20000)]
        print('%s: correlation of the share with the residual %.2f, with its square %.2f (permutation p %.3f); share = %.2f + %.1f x residual^2' % (lab, r, r2, float(np.mean(np.array(null) >= abs(r2))), sl[1], sl[0]))


if __name__ == '__main__':
    op = sys.argv[1]
    if op == 'arms':
        show_arms()
    elif op == 'same':
        same_raws('sD32', 'def', 'measured', [10, 11, 12, 14, 15, 16, 17, 18, 19])
        same_raws('sD32', 'def', 'resoff', [10, 11, 12, 14, 15, 16, 17, 18, 19])
    elif op == 'verdicts':
        verdicts()
    elif op == 'attribute':
        attribute()
