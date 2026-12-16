"""Lane restore-level: scan render logs already on disk for the restoration's tile counts and clip level.

    python -I scan_logs.py <out.tsv> <root> [<root> ...]

Walks each root (never C:/strehl-scratch/impl/rig/caps, and no folder named caps, target or .git), reads *.txt
and *.log files under 20 MB, and for each restoration report (an "in-focus tiles of 256 px (" line) records:
- used, planned, missing, near clipping (from that line);
- whether the merged planes were judged at a raised level ("near clipping = over 0.8 of a fused exposure's
  ceiling, xK"), and K;
- the largest "highlights : N planes fused" count near the report (fusion present or not);
- the member-1 plan line and the fallback line, if any;
- whether the fit was stored, failed the screen, came from the store or was given; the effective tiles;
- the target sigma; the capture named in the log's head, if any.
"""
import os
import re
import sys

SKIP = os.path.normcase(os.path.normpath('C:/strehl-scratch/impl/rig/caps'))

TILES = re.compile(r'(\d+) in-focus tiles of 256 px \((\d+) planned; (\d+) missing a reference frame, (\d+) near clipping')
RAISED = re.compile(r'near clipping = over 0\.8 of a fused exposure.s ceiling, x([\d.]+)')
FUSED = re.compile(r'highlights\s+: (\d+) planes fused')
MEMBER = re.compile(r'member-1 plan: (\d+) of (\d+) planned tiles near clipping')
FALLBACK = re.compile(r'only (\d+) cool in member 1.*?and (\d+) in the merged planes')
TARGET = re.compile(r'target Gaussian sigma ([\d.]+) px')
EFF = re.compile(r'([\d.]+) effective tiles')


def rows_of(path):
    try:
        if os.path.getsize(path) > 20 * 2 ** 20:
            return []
        text = open(path, encoding='utf-8', errors='replace').read()
    except OSError:
        return []
    if 'in-focus tiles of 256 px (' not in text:
        return []
    lines = text.splitlines()
    head = '\n'.join(lines[:60])
    mc = re.search(r'capture: (\S+)', head) or re.search(r'(stack-\d{6,}-\d+)', head)
    cap = mc.group(1) if mc else ''
    out = []
    # The context of a report is the lines since the previous report.
    start = 0
    for i, line in enumerate(lines):
        m = TILES.search(line)
        if not m:
            continue
        ctx = lines[start:i + 12]
        fused = [int(x) for x in FUSED.findall('\n'.join(lines[start:i + 40]))]
        start = i + 1
        joined = '\n'.join(ctx)
        r = RAISED.search(joined)
        mem = MEMBER.search(joined)
        fb = FALLBACK.search(joined)
        tg = TARGET.search(joined)
        after = '\n'.join(lines[i:i + 24])
        if 'not stored: it fails the screen' in after:
            fit = 'fails-screen'
        elif 'STORED fit of' in after or 'RECORDED for this stack' in after:
            fit = 'stored-fit'
        elif 'GIVEN by' in after:
            fit = 'given'
        elif 'stored for stacks' in after:
            fit = 'measured-stored'
        else:
            fit = 'other'
        e = EFF.search(after)
        out.append(dict(file=path, used=int(m.group(1)), planned=int(m.group(2)), missing=int(m.group(3)),
                        hot=int(m.group(4)), raised=r.group(1) if r else '', fused_planes=max(fused) if fused else '',
                        member=('%s/%s' % (mem.group(1), mem.group(2))) if mem else '',
                        fallback=('%s->%s' % (fb.group(1), fb.group(2))) if fb else '',
                        target=tg.group(1) if tg else '', fit=fit, eff=e.group(1) if e else '', capture=cap))
    return out


def main(out, *roots):
    rows = []
    for root in roots:
        for d, dirs, files in os.walk(root):
            dirs[:] = [x for x in dirs if os.path.normcase(os.path.normpath(os.path.join(d, x))) != SKIP
                       and x not in ('target', '.git', 'node_modules', 'caps')]
            for f in files:
                if f.endswith(('.txt', '.log')):
                    rows.extend(rows_of(os.path.join(d, f)))
    keys = ['file', 'used', 'planned', 'missing', 'hot', 'raised', 'fused_planes', 'member', 'fallback', 'target',
            'fit', 'eff', 'capture']
    with open(out, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('\t'.join(keys) + '\n')
        for r in rows:
            fh.write('\t'.join(str(r[k]) for k in keys) + '\n')
    print(len(rows), 'rows')


if __name__ == '__main__':
    main(*sys.argv[1:])
