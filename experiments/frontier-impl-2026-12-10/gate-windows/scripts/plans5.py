"""Lane gate-windows, round 5: the restoration's plan and decision of today's render (A) against the member-1 plan of
the windows-first render (C), per stack, from the logs (`STREHL_RESTORE_PLAN_LOG=1`).

  python plans5.py <out dir> <stack> ... [--pairs A-suffix C-suffix]

Default suffixes: `-A5` (today) and `-C5` (windows-first, member-1 plan). Each log's last "this render's plan" line
gives the tiles, `(x0,y0)f<a>-<b>` with `h` when refused near clipping; its "planner:" line the confident cells of
each planned tile (`c<n>` of the tile's cells, 256 at 8 px cells) and the tiles up to four cells short of half (the
margin); its outcome the
"optical restore : ON (...)" or "NOT APPLIED" / "off" line. Round 3's windows-first plan was today's by construction,
so A's tiles are round 3's too.

Per stack: both decisions, tile counts, near-clipping counts, usable (not near clipping) against the limit of 8, and
the differences: tiles only in A, only in C, in both with other reference frames, in both with another near-clip
verdict.
"""
import pathlib
import re
import sys

MIN_TILES = 8


def lines(p):
    return pathlib.Path(p).read_text(encoding='utf-8', errors='replace').splitlines()


def plan(ls):
    pl = [l for l in ls if "this render's plan" in l]
    if not pl:
        return None
    words = pl[-1].split('tiles ', 2)[-1].split() if 'tiles (' in pl[-1] else []
    out = {}
    for w in words:
        m = re.match(r'\((\d+),(\d+)\)f(\d+)-(\d+)(h?)$', w)
        out[(int(m.group(1)), int(m.group(2)))] = ((int(m.group(3)), int(m.group(4))), m.group(5) == 'h')
    return out


def per_tile(ls):
    for l in ls:
        m = re.search(r'half their (\d+) cells', l)
        if m:
            return int(m.group(1))
    return None


def planner(ls):
    pl = [l for l in ls if 'optical restore : planner:' in l]
    if not pl:
        return {}, []
    l = pl[-1]
    cells = dict(((int(a), int(b)), int(c)) for a, b, c in re.findall(r'\((\d+),(\d+)\)c(\d+)', l.split('short of half')[0]))
    short = [((int(a), int(b)), int(c)) for a, b, c in re.findall(r'\((\d+),(\d+)\)c(\d+)', l.split('short of half')[1])]
    return cells, short


def outcome(ls):
    for l in ls:
        if l.startswith('optical restore : ON (') or 'optical restore : NOT APPLIED' in l or \
                l.startswith('optical restore : off'):
            m = re.search(r'sigma ([0-9.]+) px', l)
            return ('restored (target sigma %s px)' % m.group(1)) if m else l[18:160]
    return 'no restoration line'


def main(out, stacks, sa, sc):
    for s in stacks:
        la = lines(pathlib.Path(out) / (s + sa) / 'log.txt')
        lc = lines(pathlib.Path(out) / (s + sc) / 'log.txt')
        pa, pc = plan(la), plan(lc)
        oa, oc = outcome(la), outcome(lc)
        print('== %s' % s)
        print('  A (today):           %s' % oa)
        print('  C (member-1 plan):   %s' % oc)
        if pa is None or pc is None:
            print('  plan line missing: A %s C %s' % (pa is not None, pc is not None))
            continue
        for name, p in (('A', pa), ('C', pc)):
            hot = sum(1 for v in p.values() if v[1])
            print('  %s: %3d tiles, %3d near clipping, %3d usable (limit %d, margin %+d)' % (
                name, len(p), hot, len(p) - hot, MIN_TILES, len(p) - hot - MIN_TILES))
        only_a = sorted(set(pa) - set(pc))
        only_c = sorted(set(pc) - set(pa))
        both = sorted(set(pa) & set(pc))
        frames = [t for t in both if sorted(pa[t][0]) != sorted(pc[t][0])]
        swapped = [t for t in both if pa[t][0] != pc[t][0] and sorted(pa[t][0]) == sorted(pc[t][0])]
        verdict = [t for t in both if pa[t][1] != pc[t][1]]
        print('  same tile, frames and verdict: %d (of them %d with the two frames in the other order); only in A %d, '
              'only in C %d, other frames %d, other verdict %d' % (
                  sum(1 for t in both if sorted(pa[t][0]) == sorted(pc[t][0]) and pa[t][1] == pc[t][1]),
                  len([t for t in swapped if pa[t][1] == pc[t][1]]), len(only_a), len(only_c), len(frames),
                  len(verdict)))
        ca, sha = planner(la)
        cc, shc = planner(lc)

        def fmt(ts, p, cells):
            return ' '.join('(%d,%d)f%d-%d%s%s' % (t[0], t[1], p[t][0][0], p[t][0][1], 'h' if p[t][1] else '',
                                                    ('c%d' % cells[t]) if t in cells else '') for t in ts)
        if len(pa) <= 60:
            if only_a:
                print('    only in A: %s' % fmt(only_a, pa, ca))
            if only_c:
                print('    only in C: %s' % fmt(only_c, pc, cc))
            if frames:
                print('    other frames: %s' % ' '.join('(%d,%d) A f%d-%d C f%d-%d' % (
                    t[0], t[1], pa[t][0][0], pa[t][0][1], pc[t][0][0], pc[t][0][1]) for t in frames))
            if verdict:
                print('    other verdict: %s' % ' '.join('(%d,%d) A %s C %s' % (
                    t[0], t[1], 'hot' if pa[t][1] else 'cool', 'hot' if pc[t][1] else 'cool') for t in verdict))
        if ca or cc:
            lo = lambda c: min(c.values()) if c else None
            n = per_tile(la) or per_tile(lc)
            print('  confident cells of planned tiles (of %s; a tile needs %s): A min %s, C min %s' % (
                n, n // 2 if n else None, lo(ca), lo(cc)))
            print('  tiles 1-4 cells short of half: A %s | C %s' % (
                ' '.join('(%d,%d)c%d' % (t[0], t[1], c) for t, c in sha) or '-',
                ' '.join('(%d,%d)c%d' % (t[0], t[1], c) for t, c in shc) or '-'))


if __name__ == '__main__':
    args = sys.argv[1:]
    sa, sc = '-A5', '-C5'
    if '--pairs' in args:
        i = args.index('--pairs')
        sa, sc = args[i + 1], args[i + 2]
        args = args[:i] + args[i + 3:]
    main(args[0], args[1:], sa, sc)
