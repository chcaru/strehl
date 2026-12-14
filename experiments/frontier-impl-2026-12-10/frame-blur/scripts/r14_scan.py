"""Lane frame-blur, round 14: which captures the smear report can judge (four-shot base groups), read only.

  python r14_scan.py <out.json> <captures root>...

Per `stack-*` folder with an `events.jsonl`: base four-shot groups (by group id, files whose `members` is 4 and
whose tier is base or absent), highlight groups, single-shot files, the frames on disk and their bytes, the first
event's time. Nothing is written into the captures.
"""
import collections
import json
import pathlib
import sys

out = []
for root in sys.argv[2:]:
    for d in sorted(pathlib.Path(root).glob('stack-*')):
        ev = d / 'events.jsonl'
        if not ev.is_file():
            continue
        groups = collections.defaultdict(set)
        tiers = {}
        single = 0
        first = None
        for line in ev.open(encoding='utf-8', errors='replace'):
            try:
                e = json.loads(line)
            except ValueError:
                continue
            first = first or e.get('unix_ms')
            if e.get('event') not in ('capture_buffered', 'capture_complete'):
                continue
            data = e.get('data') or {}
            for f in (data.get('response') or {}).get('files') or []:
                tier = f.get('tier') or data.get('tier') or 'base'
                if f.get('members') == 4 and f.get('group_id'):
                    groups[f['group_id']].add(f.get('name'))
                    tiers[f['group_id']] = (tier if isinstance(tier, str) else 'base', f.get('plane'))
                else:
                    single += 1
        base = [g for g, (t, _) in tiers.items() if t == 'base']
        planes = {tiers[g][1] for g in base}
        files = [p for p in d.iterdir() if p.suffix in ('.straw', '.ARW')]
        out.append(dict(folder=str(d), base_groups=len(base), base_planes=len(planes),
                        other_groups=len(tiers) - len(base), single=single, frames=len(files),
                        gb=round(sum(p.stat().st_size for p in files) / 1e9, 2), first_ms=first))
json.dump(out, open(sys.argv[1], 'w'), indent=1)
judgeable = [r for r in out if r['base_planes'] >= 8 and r['frames'] > 0]
print('captures %d; with 8 or more four-shot planes and frames on disk %d (%.1f GB)' % (
    len(out), len(judgeable), sum(r['gb'] for r in judgeable)))
for r in judgeable:
    print('  %s planes %d groups %d other %d frames %d %.1f GB' % (
        pathlib.Path(r['folder']).name, r['base_planes'], r['base_groups'], r['other_groups'], r['frames'], r['gb']))
