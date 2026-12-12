"""Lane restore-bright: summarise a render's plan report (STREHL_RESTORE_PLAN_REPORT).

  python report.py <tag> [<tag> ...]

Per render: the grid; how many tiles have a focus peak in half / a quarter of their cells; how many of those pass the
frame test; how many are near clipping (any merged sample over 0.8 of range in the 144 px crop) and by how much; the
planned and spare tiles with their share, clipping count, largest sample over range and position.
"""
import json
import pathlib
import sys

SCR = pathlib.Path('C:/strehl-scratch/impl/restore-bright/out')


def main(tags):
    for tag in tags:
        p = SCR / tag / 'plan-report.json'
        if not p.exists():
            print(tag, 'no report')
            continue
        r = json.loads(p.read_text())
        t = r['tiles']
        print('==', tag, 'range %.1f, planes %d, grid tiles %d, tile %d + margin %d' % (
            r['range'], r['planes'], len(t), r['tile'], r['margin']))
        for floor in (0.5, 0.25, 0.1, 0.0):
            sel = [x for x in t if x['share'] >= floor and (floor > 0 or x['share'] > 0)]
            fr = [x for x in sel if x['frames'] is not None]
            hot = [x for x in fr if x['over_clip'] > 0]
            print('  share >= %.2f%s: %4d tiles, %4d with frames at focus, %4d near clipping, %4d clear' % (
                floor, '' if floor > 0 else ' (any)', len(sel), len(fr), len(hot), len(fr) - len(hot)))
        allhot = [x for x in t if x['over_clip'] > 0]
        print('  grid tiles near clipping: %d of %d; over the range itself: %d' % (
            len(allhot), len(t), sum(1 for x in t if x['at_range'] > 0)))
        for kind in ('planned', 'spare'):
            rows = sorted([x for x in t if x[kind] is not None], key=lambda x: x[kind])
            print('  %s: %d' % (kind, len(rows)))
            for x in rows[:40]:
                print('    #%-3d x0 %5d y0 %5d share %.3f focus %6.2f frames %-8s max/range %.3f over %5d at-range %5d by plane %s' % (
                    x[kind], x['x0'], x['y0'], x['share'], x['focus'] if x['focus'] is not None else -1,
                    x['frames'], x['max_over_range'], x['over_clip'], x['at_range'], x['over_clip_by_plane']))


if __name__ == '__main__':
    main(sys.argv[1:])
