"""Which captures hold companion samples at the pin, from highlight reports earlier renders left in scratch.

  python -I reports.py <out.tsv> <report> [<report> ...]

For each report: the capture (stack.json `capture` beside it, else the `cmd:` line of stack.log), the fused
records, the records with companion_near_pin > 0 and >= 256 (the Checks line's count), the largest near_pin, and
auto's count where the report has it. Read only; aggregated per capture (the largest over its renders).
"""
import json
import pathlib
import re
import sys


def capture_of(rep):
    d = rep.parent
    for name in ('stack.json',):
        p = d / name
        if p.is_file():
            try:
                c = json.loads(p.read_text(encoding='utf-8')).get('capture')
                if c:
                    return c
            except Exception:
                pass
    logs = [d / 'stack.log', d / 'out' / 'render.log'] + sorted(d.glob('*.log')) + sorted(d.glob('*.txt'))
    for p in logs:
        if p.is_file():
            with open(p, encoding='utf-8', errors='replace') as f:
                for _ in range(60):
                    line = f.readline()
                    if not line:
                        break
                    m = re.search(r'(stack-\d{13}-\d+)', line)
                    if m:
                        return m.group(1)
    return None


per = {}
args = sys.argv[2:]
if len(args) == 1 and args[0].endswith('.txt'):
    args = [x.strip().lstrip('\ufeff') for x in open(args[0], encoding='utf-8') if x.strip()]
for arg in args:
    rep = pathlib.Path(arg)
    cap = capture_of(rep)
    n = pos = big = 0
    most = 0
    auto = None
    for line in open(rep, encoding='utf-8', errors='replace'):
        try:
            r = json.loads(line)
        except json.JSONDecodeError:
            continue
        if 'companion_near_pin' not in r:
            continue
        n += 1
        v = r.get('companion_near_pin') or 0
        pos += v > 0
        big += v >= 256
        most = max(most, v)
        a = r.get('pinned_hue_auto')
        if a:
            auto = max(auto or 0, a['companion_clipped_photosites'])
    key = pathlib.Path(cap).name if cap else '?'
    prev = per.get(key)
    row = (n, pos, big, most, auto, str(rep))
    if prev is None or (row[3], row[0]) > (prev[3], prev[0]):
        per[key] = row
with open(sys.argv[1], 'w', encoding='utf-8') as out:
    out.write('capture\trecords\tnear_pin>0\tnear_pin>=256\tmost near_pin\tmost auto count\treport\n')
    for k in sorted(per):
        out.write('%s\t%d\t%d\t%d\t%d\t%s\t%s\n' % ((k,) + per[k][:4] + (per[k][4], per[k][5])))
print(open(sys.argv[1], encoding='utf-8').read())
