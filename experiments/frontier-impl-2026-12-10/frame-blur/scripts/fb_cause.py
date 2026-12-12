"""Lane frame-blur: the smeared frames against time and the records (the cause).

  python fb_cause.py <members.jsonl> [...] --tau <tau>

For the beetle (n1-n4), the day 2 pair and night 2's stacks: each member's time (its group's capture_intent plus the
member's `seconds`, from events.jsonl), the time since the hold settled, the share of members under tau per two
minutes, and whether smears cluster: the share flagged after a flagged member (in capture order) against the share
after an unflagged one. A burst of shaking longer than one member's spacing (about 3.7 s at 1 s, 6 s at 3.2 s) makes
the first larger than the second; independent short events leave them equal.
"""
import collections
import json
import pathlib
import sys

import numpy as np

CAPS = {
    'n1': 'night3/stack-1797077710177-12054', 'n2': 'night3/stack-1797078314399-12054',
    'n3': 'night3/stack-1797078967033-12054', 'n4': 'night3/stack-1797079348439-12054',
    'held': 'day2/stack-1797021511920-643', 'furn': 'day2/stack-1797021674712-643',
    'nstack1': 'stack-1796982961906-8919', 'nstack2': 'stack-1796984585152-8919',
}
ROOT = pathlib.Path('C:/strehl-scratch/impl/rig/caps')


def events(tag):
    ev = [json.loads(l) for l in open(ROOT / CAPS[tag] / 'events.jsonl', encoding='utf-8')]
    intent = {}
    marks = {}
    for e in ev:
        if e['event'] == 'capture_intent':
            intent.setdefault(e['data']['ordinal'], []).append(e['unix_ms'])
        if e['event'] in ('hold_applied', 'holds_settled', 'hold_released', 'created', 'finished'):
            marks.setdefault(e['event'], e['unix_ms'])
    return intent, marks


def local(ms):
    import datetime
    return datetime.datetime.fromtimestamp(ms / 1000).strftime('%H:%M:%S')


args = sys.argv[1:]
tau = float(args[args.index('--tau') + 1])
rows = []
for p in [a for a in args if a.endswith('.jsonl')]:
    rows += [json.loads(l) for l in open(p)]
for tag in CAPS:
    rs = [r for r in rows if r['tag'] == tag and r.get('s') is not None and r.get('tier', 'base') == 'base']
    if not rs:
        continue
    intent, marks = events(tag)
    seen = collections.Counter()
    gtime = {}
    for r in sorted(rs, key=lambda r: (r['t_ms'], r['member'])):
        k = (r['ordinal'], r['group'])
        if k not in gtime:
            gtime[k] = intent[r['ordinal']][seen[r['ordinal']]] if seen[r['ordinal']] < len(intent[r['ordinal']]) \
                else r['t_ms']
            seen[r['ordinal']] += 1
        r['when'] = gtime[k] + 1000 * (r.get('member_s') or 0)
    rs.sort(key=lambda r: r['when'])
    t0 = marks.get('holds_settled', rs[0]['when'])
    fl = np.array([r['s'] < tau for r in rs])
    tm = np.array([(r['when'] - t0) / 1000 for r in rs])
    after = fl[1:][fl[:-1]]
    after_not = fl[1:][~fl[:-1]]
    print('== %s: %d members, %s to %s; hold applied %s, settled %s, released %s; flagged %.2f' % (
        tag, len(rs), local(rs[0]['when']), local(rs[-1]['when']),
        local(marks['hold_applied']) if 'hold_applied' in marks else '-',
        local(marks['holds_settled']) if 'holds_settled' in marks else '-',
        local(marks['hold_released']) if 'hold_released' in marks else '-', fl.mean()))
    bins = np.arange(0, tm.max() + 120, 120)
    print('   per 2 min since the settle (or the first frame): ' + ' '.join(
        '%d-%d:%d/%d' % (a / 60, b / 60, fl[(tm >= a) & (tm < b)].sum(), ((tm >= a) & (tm < b)).sum())
        for a, b in zip(bins[:-1], bins[1:]) if ((tm >= a) & (tm < b)).sum()))
    print('   flagged after a flagged member %s; after an unflagged one %s' % (
        '%.2f (%d)' % (after.mean(), len(after)) if len(after) else '-',
        '%.2f (%d)' % (after_not.mean(), len(after_not)) if len(after_not) else '-'))
    print('   s of flagged members: median %s, under 0.85 %d' % (
        '%.3f' % np.median([r['s'] for r in rs if r['s'] < tau]) if fl.any() else '-', sum(r['s'] < 0.85 for r in rs)))
