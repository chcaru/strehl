"""Index a capture's four-shot groups by shutter: which groups are short (highlight) and which base.

  python index.py <capture folder> <out.json>

Reads events.jsonl (capture_buffered): every group's files, member order, focus, ordinal and the
commanded shutter (Sony's numerator << 16 | denominator). A highlight group is any group whose
shutter is shorter than the capture's most common one; its base partner is the base group of the
same focus position taken last before it.
"""
import collections
import json
import pathlib
import sys


def seconds(code):
    n, d = code >> 16, code & 0xFFFF
    return n / d if d else float('nan')


def index(src):
    groups = []
    for line in open(src / 'events.jsonl', encoding='utf-8'):
        e = json.loads(line)
        if e['event'] != 'capture_buffered':
            continue
        d = e['data']
        files = d['response'].get('files') or []
        if not files:
            continue
        files = sorted(files, key=lambda f: f['member_index'])
        groups.append({'ordinal': d['ordinal'], 'shutter_s': seconds(d['exposure']['shutter']),
                       'group': files[0]['group_id'], 'focus': d['response'].get('focus'),
                       'unix_ms': e['unix_ms'], 'members': [f['name'] for f in files],
                       'keys': sorted(k for k in d if k not in ('response',))})
    common = collections.Counter(round(g['shutter_s'], 6) for g in groups).most_common(1)[0][0]
    last_base = {}
    for g in groups:
        g['tier'] = 'base' if round(g['shutter_s'], 6) == common else 'short'
        if g['tier'] == 'base':
            last_base[g['focus']] = g
        else:
            b = last_base.get(g['focus'])
            g['base'] = b['members'] if b else None
    return groups


if __name__ == '__main__':
    src = pathlib.Path(sys.argv[1])
    g = index(src)
    json.dump(g, open(sys.argv[2], 'w'), indent=1)
    c = collections.Counter((x['tier'], round(x['shutter_s'], 5), len(x['members'])) for x in g)
    print(src.name, dict(c), 'keys', g[0]['keys'])
