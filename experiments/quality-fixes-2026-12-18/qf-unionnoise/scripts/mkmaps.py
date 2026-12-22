"""qf-unionnoise: the union's solved alignment, cut into one map per pass, so that every pass is drawn on the union's own grid.

    python -I mkmaps.py <union map> <out dir>

Joined plane i (from 0) is plane i // 3 of pass i % 3 (the finish lane's record: joined plane = 3 x (plane - 1) + pass).
The digest is the engine's (warpmap.rs, FNV-1a over name and size of the frames the map is indexed by); it is checked on
the union's own map before anything is written. With STREHL_COVER=0 a pass drawn through its cut map has the union's pixels.
Reads names and sizes only."""
import json
import pathlib
import sys

CAPS = pathlib.Path('C:/strehl-scratch/impl/rig/caps')
PASSES = ['stack-1797937805213-651', 'stack-1797942814101-651', 'stack-1797948399444-651']


def planes(folder):
    """First member of every base group, by plane."""
    out = {}
    for line in open(folder / 'events.jsonl', encoding='utf-8'):
        e = json.loads(line)
        if e['event'] != 'capture_buffered':
            continue
        d = e['data']
        f = sorted(d['response']['files'], key=lambda f: f['member_index'])
        tier = f[0].get('tier') or d.get('tier') or 'base'
        if tier == 'base':
            out[d.get('ordinal', f[0].get('plane'))] = [v['name'] for v in f]
    return [out[k] for k in sorted(out)]


def digest(entries):
    h = 0xcbf29ce484222325
    for name, size in entries:
        for b in name.encode() + b'\0' + size.to_bytes(8, 'little') + b'\0':
            h = (h ^ b) * 0x100000001b3 & 0xffffffffffffffff
    return '%016x' % h


def size(folder, name):
    for n in (name + '.straw', name):
        if (folder / n).exists():
            return n, (folder / n).stat().st_size
    raise FileNotFoundError(name)


def digests(folder, groups):
    """The digest under each guess of which files the map is indexed by."""
    out = {}
    for label, pick in (('member 1', [g[0] for g in groups]), ('all base', [n for g in groups for n in g])):
        s = [size(folder, n) for n in pick]
        out[label + ', stored name'] = digest(s)
        out[label + ', raw name'] = digest([(n.removesuffix('.straw'), z) for n, z in s])
    return out


def main(union_map, outdir):
    text = pathlib.Path(union_map).read_text(encoding='utf-8').splitlines()
    head = {s.split(' ', 1)[0]: s.split(' ', 1)[1] for s in text if ' ' in s and not s[0].isdigit() and s[0] != '#'}
    rows = {int(s.split(' ', 1)[0]): s.split(' ', 1)[1] for s in text if s and s[0].isdigit()}
    union = CAPS / 'javanica-union' / 'passes-1-2-3'
    g = planes(union)
    got = digests(union, g)
    how = [k for k, v in got.items() if v == head['stack-digest']]
    print('union: %d planes, map says %s, digests %s' % (len(g), head['stack-digest'], got))
    if not how:
        raise SystemExit('the digest rule does not reproduce the union map: stop')
    out = pathlib.Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    for p, name in enumerate(PASSES):
        folder = CAPS / 'javanica' / name
        g = planes(folder)
        d = digests(folder, g)[how[0]]
        body = [rows[3 * k + p] for k in range(len(g))]
        lines = text[:3 + 1] + ['stack-name ' + name, 'stack-digest ' + d, 'frames %d' % len(g), 'plane ' + head['plane'],
                                'reference 53', 'strategy ' + head['strategy'], 'resampler ' + head['resampler'],
                                'heldout-px none', 'cycle-floor-px none',
                                'note the union passes-1-2-3 map, joined planes %d mod 3' % p,
                                '# idx state a_re a_im b_re b_im | scale-1, rot, dx, dy']
        lines += ['%d %s' % (k, r) for k, r in enumerate(body)] + ['end %d' % len(g), '']
        (out / ('p%d.warpmap.txt' % (p + 1))).write_text('\n'.join(lines), encoding='utf-8', newline='\n')
        print('pass %d: %d planes, digest %s (%s)' % (p + 1, len(g), d, how[0]))
    print('header lines kept:', text[:4])


main(*sys.argv[1:3])
