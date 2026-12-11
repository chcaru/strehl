"""Lane c8b: the round's repeat series through a furnace start, kept as member positions
(`experiments/frontier-2026-12-10/rig/results-memberstack-<tag>.json`, from `rig/memberstack.py`),
rewritten as a four-shot group record (version 1) for `strehl stillness trace`.

  python memberstack_record.py stillE <out dir>    1 s series, 44 groups (capture folder no longer kept)
  python memberstack_record.py stillD <out dir>    3.2 s series, 30 groups (capture kept: read only)

Writes <tag>-record.json (all groups) and <tag>-record-off.json (the furnace-off groups alone: the
failing input, a series with no step), and prints each group's furnace state.

Conventions. memberstack.py stores per member the median over windows of the scene's displacement
against member 1 as (y, x) from skimage's phase correlation. The record's `position` is (x, y), x
across, y down, member k's photosite p + position sees member 1's p, which is minus that displacement
(lane c3c2's record: Python (y, x) = minus the Rust's; checked below against the nominal sequence
[[0, 0], [1, 0], [1, -1], [0, -1]] of memberstack.py, which in the record's convention reads
member 2 (0, -1), member 3 (1, -1), member 4 (1, 0) on the 2 s product record).
`offset` is the position rounded per axis, `residual` = position - offset.

Times. stillD: each group's `capture_buffered` unix_ms from its journal (one per group, at its end;
the record's `captured_unix_ms` is that binding event's time). stillE: its folder is gone; the
furnace unit kept per group t_s = (mid - t0) / 1000 with mid = buffered - period / 2 and
t0 = first buffered - period (`rig/furnace_an.py`), and printed the restore at +109 s (rounded).
The thermostat log fixes t0: the restore (1796908545564) lies 108.5 to 109.5 s after t0, and the
first furnace-running read (1796908547119) lies after group 15's mid and at or before group 16's,
so t0 lies in (1796908436064, 1796908436551]; the midpoint is used (+-0.25 s, DERIVED).
Furnace state per group: the last thermostat read at or before the group's mid (as furnace_an.py).
"""
import json
import pathlib
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
RIG = ROOT / 'experiments' / 'frontier-2026-12-10' / 'rig'
SERIES = {
    'stillE': dict(furnace='results-furnace-1s.json', tag='stillE-100-1', t0=(1796908436064 + 1796908436551) / 2),
    'stillD': dict(furnace='results-furnace.json', tag='stillD-100-3.2', t0=None),
}


def main():
    name, out = sys.argv[1], pathlib.Path(sys.argv[2])
    cfg = SERIES[name]
    ms = json.loads((RIG / ('results-memberstack-%s.json' % name)).read_text(encoding='utf-8'))
    fur = json.loads((RIG / cfg['furnace']).read_text(encoding='utf-8'))
    rows = fur['rows']
    assert len(rows) == len(ms['groups']), (len(rows), len(ms['groups']))
    period = statistics.median(b['t_s'] - a['t_s'] for a, b in zip(rows, rows[1:])) * 1000
    if cfg['t0'] is None:
        ev = pathlib.Path(ms['stack']) / 'events.jsonl'
        buffered = [json.loads(l)['unix_ms'] for l in ev.open(encoding='utf-8')
                    if l.strip() and json.loads(l)['event'] == 'capture_buffered']
        assert len(buffered) == len(rows), (len(buffered), len(rows))
        ends = buffered
        source = 'capture_buffered from %s (read only)' % ev
    else:
        ends = [round(cfg['t0'] + r['t_s'] * 1000 + period / 2) for r in rows]
        source = 'derived from the furnace unit t_s and the thermostat log, +-0.25 s'
    groups = []
    for g, r, end in zip(ms['groups'], rows, ends):
        assert g['index'] == r['group']
        members = []
        for k, m in enumerate(g['members']):
            if m['median'] is None:
                members.append({'member': k + 2, 'offset': [0, 0], 'residual': None,
                                'position': [None, None], 'structure': None, 'spread': None, 'gain': None})
                continue
            y, x = m['median']
            pos = [-x, -y]
            off = [round(v) for v in pos]
            members.append({'member': k + 2, 'offset': off, 'residual': [pos[0] - off[0], pos[1] - off[1]],
                            'position': pos, 'structure': None,
                            'spread': [m['spread'][1], m['spread'][0]] if m['spread'] else None, 'gain': None})
        groups.append({'frame': g['index'], 'plane': g['plane'], 'group_id': g['group'], 'target': g['target'],
                       'captured_unix_ms': int(end), 'member1': None, 'measured_by': 'memberstack.py',
                       'members': members, 'witness': None, 'windows': None, 'verdict': None, 'reason': None,
                       'members_used': None, 'furnace_state': r['state']})
    rec = {'version': 1, 'capture': None, 'source': 'lane c8b memberstack_record.py from rig/results-memberstack-%s.json; times %s' % (name, source),
           'groups': groups}
    out.mkdir(parents=True, exist_ok=True)
    (out / ('%s-record.json' % name)).write_text(json.dumps(rec, indent=1) + '\n', encoding='utf-8')
    off = dict(rec, groups=[g for g in groups if g['furnace_state'] == 0])
    (out / ('%s-record-off.json' % name)).write_text(json.dumps(off, indent=1) + '\n', encoding='utf-8')
    # The convention check: each member's median position against the nominal sequence.
    for k in range(3):
        xs = [g['members'][k]['position'] for g in groups if g['members'][k]['position'][0] is not None]
        print('member %d median position (x, y) = (%+.2f, %+.2f)' % (
            k + 2, statistics.median(p[0] for p in xs), statistics.median(p[1] for p in xs)))
    on = [g['frame'] for g in groups if g['furnace_state'] == 1]
    print('%s: %d groups, period %.2f s, furnace running in frames %d..%d (planes %d..%d); %d off groups in the off record'
          % (name, len(groups), period / 1000, on[0], on[-1], on[0] + 1, on[-1] + 1, len(off['groups'])))


if __name__ == '__main__':
    main()
