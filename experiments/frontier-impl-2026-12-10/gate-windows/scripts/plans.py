"""Lane gate-windows, round 3: the restoration's plan and decision of today's render (A) against the windows-first
render (B) of each stack, from the logs (`STREHL_RESTORE_PLAN_LOG=1`).

  python plans.py <out dir> <stack> ...

A's plan is the line "this render's plan" of `<stack>-A-e2e`; B's planning pass logs today's plan ("today's plan
(windows-first takes it)") and B's own restoration then logs "this render's plan" again: all three must list the
same tiles. Each render's outcome is its "optical restore : ON (...)" or "NOT APPLIED" / "off" line.
"""
import pathlib
import re
import sys


def lines(p):
    return pathlib.Path(p).read_text(encoding='utf-8', errors='replace').splitlines()


def tiles(line):
    return line.split('tiles ', 2)[-1].strip() if 'tiles (' in line else ''


def outcome(ls):
    for l in ls:
        if l.startswith('optical restore : ON (') or 'optical restore : NOT APPLIED' in l or l.startswith('optical restore : off'):
            m = re.search(r'sigma ([0-9.]+) px', l)
            return ('restored, target sigma %s px' % m.group(1)) if m else l[18:110]
    return 'no restoration line'


def main(out, stacks):
    for s in stacks:
        a = lines(pathlib.Path(out) / ('%s-A-e2e' % s) / 'log.txt')
        b = lines(pathlib.Path(out) / ('%s-B-e2e' % s) / 'log.txt')
        pa = [tiles(l) for l in a if "this render's plan" in l]
        today = [tiles(l) for l in b if "today's plan (windows-first takes it)" in l]
        today_line = [l for l in b if "today's plan (windows-first takes it)" in l]
        pb = [tiles(l) for l in b if "this render's plan" in l]
        # B's log: the planning pass's own plan line first, then the windows-first render's.
        b_own = pb[-1] if pb else ''
        same = bool(pa) and bool(today) and pa[-1] == today[-1] == b_own
        n = pa[-1].count('(') if pa else 0
        print('%-6s A: %-34s | B: %-34s | tiles %3d | A plan == today\'s in B == B\'s: %s' % (
            s, outcome(a), outcome(b[::-1]), n, same))
        if today_line:
            print('       B planning pass: %s' % today_line[-1].split('restore : ')[1][:120])


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2:])
