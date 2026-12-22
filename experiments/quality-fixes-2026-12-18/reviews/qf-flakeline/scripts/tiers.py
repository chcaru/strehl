"""Which captures hold highlight groups: tiers, shutters and planes, read from each capture's own events."""
import collections
import json
import pathlib

CAPS = {
    'weevil': 'D:/StrehlCaptures/stack-1795460665629-8651',
    'dragonfly': 'D:/StrehlCaptures/stack-1795713444768-14989',
    'night11': 'C:/strehl-scratch/impl/rig/caps/night11/product/stack-1797591159745-115392',
    'butterfly-ladder': 'D:/StrehlCaptures/stack-1796648455445-2293',
    'ggs-ladder': 'D:/StrehlCaptures/stack-1796555766941-2293',
    'ggs': 'D:/StrehlCaptures/stack-1796516720085-650',
    'gs': 'D:/StrehlCaptures/stack-1796268703331-23913',
    'javanica-1': 'C:/strehl-scratch/impl/rig/caps/javanica/stack-1797937805213-651',
}
for n, c in CAPS.items():
    tiers, keys, shut = collections.Counter(), set(), collections.Counter()
    planes = collections.defaultdict(set)
    for s in open(pathlib.Path(c) / 'events.jsonl', encoding='utf-8'):
        e = json.loads(s)
        d = e.get('data') or {}
        if e['event'] == 'capture_buffered':
            t = d.get('tier') or 'base'
            tiers[t] += 1
            planes[t].add(d.get('ordinal'))
            keys |= set(d)
            sh = d.get('shutter') or d.get('shutter_code') or (d.get('settings') or {}).get('shutter')
            shut[(t, str(sh))] += 1
    print(n, dict(tiers), {k: len(v) for k, v in planes.items()}, dict(shut))
print(sorted(keys))
