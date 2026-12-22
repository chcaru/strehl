"""qf-lightwarn: every capture that warns, its warning set against the frames' mean light.

    python -I explain.py <scan dir> <out.txt>

For each capture whose summary warns (`<scan dir>/summary.jsonl`), from its reader lines:
- the largest step (planes a, b): the warning's median step, the step of the frame's mean light over black (green
  sites, every block), the four colours' median steps, and the link of two planes ending at b less the step before
  (a, b) read another way: links of two planes, (a-1 -> b) - (a-1 -> a);
- the window (planes a to b): the change the warning read, and the change of the frame's mean light over the same
  planes;
- the near-clip blocks of the frames at the step.
Verdict: `light` when the mean agrees with the median within a third of the larger and with the same sign, for
the step and for the window (each that warns); `not shown` otherwise (a candidate false alarm, to be looked at).
"""
import json
import math
import pathlib
import sys


def pct(x):
    return 100.0 * math.expm1(x)


def green(v):
    m = v.get('mean_dn')
    return 0.5 * (m[1] + m[2]) if m else None


def agrees(a, b):
    return a * b > 0 and abs(a - b) <= max(abs(a), abs(b)) / 3


def main():
    scan = pathlib.Path(sys.argv[1])
    rows = [json.loads(x) for x in open(scan / 'summary.jsonl', encoding='utf-8') if x.strip()]
    out = []
    files = {f.name: f for f in scan.glob('*.jsonl')}
    for r in rows:
        if not (r.get('step_warns') or r.get('window_warns')):
            continue
        p = pathlib.Path(r['path'])
        name = '%s-%s.jsonl' % (p.parent.name, p.name)
        lines = [json.loads(x) for x in files[name].read_text(encoding='utf-8').splitlines() if x.strip()]
        by = {v['plane']: v for v in lines}
        links = {v['plane']: {l[0]: l for l in (v.get('light') or {}).get('links', [])} for v in lines}
        verdict = []
        text = ['%s  (planes %d)' % (r['path'], r['planes'])]
        if r.get('step_warns'):
            a, b = r['largest_step_planes']
            med = links[b][a][2]
            mean = math.log(green(by[b]) / green(by[a]))
            sites = ' '.join('%.1f' % pct(s) if s is not None else '-' for s in links[b][a][3])
            two = None
            if (a - 1) in links[b] and (a - 1) in links[a]:
                two = links[b][a - 1][2] - links[a][a - 1][2]
            ok = agrees(med, mean)
            verdict.append(ok)
            text.append('  step %d-%d: median %+.2f %%, frame mean %+.2f %%, colours %s, by links of two %s, '
                        'near-clip blocks %s / %s -> %s' % (
                            a, b, pct(med), pct(mean), sites, '%+.2f %%' % pct(two) if two is not None else '-',
                            by[a].get('near_clip_blocks'), by[b].get('near_clip_blocks'),
                            'agrees' if ok else 'DIFFERS'))
        if r.get('window_warns'):
            a, b = r['window16_planes']
            mean = math.log(green(by[b]) / green(by[a]))
            med = math.log1p(r['window16_pct'] / 100.0) * (1 if mean >= 0 else -1)
            # the warning's sign: from the chained links of one plane
            s = sum(links[q][q - 1][2] for q in range(a + 1, b + 1) if (q - 1) in links.get(q, {}))
            med = math.copysign(abs(med), s)
            ok = agrees(med, mean)
            verdict.append(ok)
            text.append('  window %d-%d: warning %+.2f %%, frame mean %+.2f %% -> %s' % (
                a, b, pct(med), pct(mean), 'agrees' if ok else 'DIFFERS'))
        text.append('  verdict: %s' % ('light' if all(verdict) else 'not shown'))
        out.append('\n'.join(text))
    n = len(out)
    shown = sum(o.endswith('light') for o in out)
    head = 'captures that warn: %d; the frames\' mean light shows the change: %d; not shown: %d' % (n, shown, n - shown)
    open(sys.argv[2], 'w', encoding='utf-8').write(head + '\n\n' + '\n\n'.join(out) + '\n')
    print(head)
    for o in out:
        if not o.endswith('light'):
            print(o)


if __name__ == '__main__':
    main()
