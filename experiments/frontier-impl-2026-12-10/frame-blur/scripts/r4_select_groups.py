"""Lane frame-blur, round 4: whole four-shot groups of the owner's library for the reference-free verdict.

  python r4_select_groups.py <spec out>

Read only. For each four-shot stack of round 3's library pairs: its base groups with four members (the plane's
last group, as the stack uses it), twelve spread evenly over the stack, every member. Writes a fb_measure spec.
"""
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2] / 'reviews' / 'restore-gear'))
import frames  # noqa: E402

D = pathlib.Path('D:/StrehlCaptures')
STACKS = ['1794689780304-11226', '1794786793543-11226', '1795082306428-20449', '1795114440478-21246',
          '1795476520452-8651', '1795478933629-8651', '1795860804269-14989', '1795947971615-23060',
          '1796516720085-650', '1796555766941-2293', '1796590004308-2293', '1796648455445-2293',
          '1796815577662-6379', '1796817766087-6379', '1796854665711-8919']
lines = []
for s in STACKS:
    f = D / ('stack-' + s)
    tiers = {}
    for l in open(f / 'events.jsonl', encoding='utf-8'):
        e = json.loads(l)
        if e['event'] == 'capture_buffered':
            for x in e['data']['response'].get('files') or []:
                tiers[x['name'] + '.straw'] = x.get('tier') or e['data'].get('tier') or 'base'
    fr = sorted(f.glob('frame-*.ARW.straw'))
    fm = frames.frame_map(f)
    groups = {}
    for p, m in zip(fr, fm):
        if tiers.get(p.name, 'base') != 'base':
            continue
        groups.setdefault(m['ordinal'], {}).setdefault(m['group'], []).append(p.name)
    use = []
    for o in sorted(groups):
        g = list(groups[o].values())[-1]
        if len(g) == 4:
            use.append(g)
    if len(use) < 4:
        print('skip', s, len(use))
        continue
    k = min(12, len(use))
    pick = [use[round(i * (len(use) - 1) / max(1, k - 1))] for i in range(k)]
    names = sorted({n for g in pick for n in g})
    lines.append('lib4:%s\t%s\t%s\n' % (s, f, ','.join(names)))
    print(s, k, 'groups', len(names), 'frames')
pathlib.Path(sys.argv[1]).write_text(''.join(lines))
