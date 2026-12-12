"""Lane frame-blur, round 3: which frames of the owner's library to measure for the whole-stack verdict.

  python r3_select.py <spec out> <pairs out>

Read only (journals and manifests). For each pair (a stack, a reference stack of the same subject over overlapping
focus positions, chosen by focus range and date from the library's manifests): the stack's base four-shot (or
single) groups whose focus lies inside the reference's range, eight spread evenly, member 1 of each; for each, the
reference's base member-1 frame nearest in focus. Writes a fb_measure spec (tag, folder, frame list) and the pairs.
"""
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2] / 'reviews' / 'restore-gear'))
import frames  # noqa: E402

D = pathlib.Path('D:/StrehlCaptures')
PAIRS = [  # (stack, reference): same subject, overlapping positions (manifests), the reference taken first
    ('1794689780304-11226', '1794689213508-11226'),
    ('1794786793543-11226', '1794785495615-11226'),
    ('1795114440478-21246', '1795082306428-20449'),
    ('1795478933629-8651', '1795476520452-8651'),
    ('1795640925619-14989', '1795638138175-14989'),
    ('1795649995211-14989', '1795638138175-14989'),
    ('1795947971615-23060', '1795860804269-14989'),
    ('1796555766941-2293', '1796516720085-650'),
    ('1796648455445-2293', '1796590004308-2293'),
    ('1796817766087-6379', '1796815577662-6379'),
    ('1796854665711-8919', '1796817766087-6379'),
]


def base_firsts(folder):
    tiers = {}
    for l in open(folder / 'events.jsonl', encoding='utf-8'):
        e = json.loads(l)
        if e['event'] == 'capture_buffered':
            for f in e['data']['response'].get('files') or []:
                tiers[f['name'] + '.straw'] = f.get('tier') or e['data'].get('tier') or 'base'
    fr = sorted(folder.glob('frame-*.ARW.straw'))
    fm = frames.frame_map(folder)
    return [(p.name, m['focus']) for p, m in zip(fr, fm)
            if m['member'] == 1 and tiers.get(p.name, 'base') == 'base' and m['focus'] is not None]


spec, pairs = {}, []
for s, r in PAIRS:
    sf, rf = D / ('stack-' + s), D / ('stack-' + r)
    a, b = base_firsts(sf), base_firsts(rf)
    lo, hi = min(f for _, f in b), max(f for _, f in b)
    inside = [x for x in a if lo <= x[1] <= hi]
    if len(inside) < 3:
        print('skip', s, r, len(inside))
        continue
    k = min(8, len(inside))
    pick = [inside[round(i * (len(inside) - 1) / max(1, k - 1))] for i in range(k)]
    for name, foc in pick:
        rn, rfoc = min(b, key=lambda x: abs(x[1] - foc))
        spec.setdefault(str(sf), set()).add(name)
        spec.setdefault(str(rf), set()).add(rn)
        pairs.append(dict(stack=sf.name, frame=name, focus=foc, ref=rf.name, ref_frame=rn, ref_focus=rfoc))
    print(s, 'against', r, k, 'frames')
pathlib.Path(sys.argv[1]).write_text(''.join('lib\t%s\t%s\n' % (f, ','.join(sorted(n))) for f, n in spec.items()))
pathlib.Path(sys.argv[2]).write_text(json.dumps(pairs, indent=0))
print(sum(len(n) for n in spec.values()), 'frames to measure')
