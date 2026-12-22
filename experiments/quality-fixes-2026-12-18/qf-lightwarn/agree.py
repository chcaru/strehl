"""qf-lightwarn: the block median against the frame mean, link by link, over every capture read.

    python -I agree.py <scan dir> <out.txt> [<label>=<file name> ...]

For each capture's reader lines (`<scan dir>/*.jsonl`, not summary.jsonl): every link of one plane (planes p-1 and
p both read at the same exposure) gives the warning's step (the median of per-block log ratios, near-clip blocks
left out) and the step of the frame's mean light over black (green sites, every block, near-clip ones too). Light
that changes moves both alike; focus moving light about (highlights coming into focus on a shiny subject) keeps the
frame's total nearly constant but can move single blocks. Per capture: links, the largest |median step| and
|mean step|, the largest |median - mean|, the share of links where they differ by more than 1 %, and the most
near-clip blocks in a frame. Captures named by label are listed first.
"""
import json
import math
import pathlib
import sys


def pct(x):
    return 100.0 * math.expm1(x)


def main():
    scan, out = pathlib.Path(sys.argv[1]), sys.argv[2]
    labels = dict(a.split('=', 1)[::-1] for a in sys.argv[3:])
    rows = []
    for f in sorted(scan.glob('*.jsonl')):
        if f.name == 'summary.jsonl':
            continue
        lines = [json.loads(x) for x in f.read_text(encoding='utf-8').splitlines() if x.strip()]
        by = {v['plane']: v for v in lines}
        med, mea, dif, clip = [], [], [], 0
        for v in lines:
            m = v.get('mean_dn')
            clip = max(clip, v.get('near_clip_blocks') or 0)
            one = {l[0]: l for l in (v.get('light') or {}).get('links', [])}.get(v['plane'] - 1)
            u = by.get(v['plane'] - 1)
            if not one or not m or not u or not u.get('mean_dn'):
                continue
            g1, g0 = 0.5 * (m[1] + m[2]), 0.5 * (u['mean_dn'][1] + u['mean_dn'][2])
            if g1 <= 0 or g0 <= 0:
                continue
            a, b = one[2], math.log(g1 / g0)
            med.append(pct(a))
            mea.append(pct(b))
            dif.append(pct(a) - pct(b))
        if not med:
            continue
        name = f.name[:-len('.jsonl')]
        rows.append((labels.get(f.name, ''), name, len(med), max(map(abs, med)), max(map(abs, mea)),
                     max(map(abs, dif)), sum(abs(d) > 1.0 for d in dif) / len(dif), clip))
    rows.sort(key=lambda r: (r[0] == '', -r[5]))
    text = ['%-14s %-58s %5s %8s %8s %9s %8s %6s' % ('label', 'capture', 'links', 'median', 'mean', '|med-mean|',
                                                    '>1 %', 'clip')]
    for r in rows:
        text.append('%-14s %-58s %5d %8.2f %8.2f %9.2f %7.0f%% %6d' % (r[0], r[1][:58], r[2], r[3], r[4], r[5],
                                                                     100 * r[6], r[7]))
    open(out, 'w', encoding='utf-8').write('\n'.join(text) + '\n')
    print('\n'.join(text[:40]))


if __name__ == '__main__':
    main()
