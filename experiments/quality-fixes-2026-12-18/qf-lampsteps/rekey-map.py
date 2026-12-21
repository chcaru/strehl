"""qf-lampsteps: a copy of a solved warp map whose stack identity names an equalised copy of the capture.

    python -I rekey-map.py <map in> <original capture> <copy> <groups json (analyse.py output)> <first plane>
                           <last plane> <map out>

The engine checks a named map against the bracket by a 64-bit FNV-1a digest over each frame's file name and
byte size (strehl-core warpmap.rs `StackIdentity::from_entries`); the bracket is member 1 of each base plane, in
plane order. A rescaled frame packs to another size, so the map would be refused. This writes the map unchanged
except its `stack-digest` line. It refuses unless the digest computed from the ORIGINAL capture's files equals
the map's own (the entry list is the engine's), and prints the new digest. Placements are not touched.
"""
import json
import os
import sys


def fnv(entries):
    h = 0xcbf29ce484222325
    for n, s in entries:
        for b in n.encode() + b'\x00' + s.to_bytes(8, 'little') + b'\x00':
            h ^= b
            h = (h * 0x100000001b3) & 0xffffffffffffffff
    return '%016x' % h


def main():
    src, cap, copy, groups, p0, p1, dst = sys.argv[1:8]
    p0, p1 = int(p0), int(p1)
    base = sorted((g for g in json.load(open(groups))['groups'] if g['tier'] == 'base' and p0 <= g['plane'] <= p1),
                  key=lambda g: g['plane'])
    names = [g['files'][0] for g in base]
    lines = open(src, encoding='utf-8').read().split('\n')
    old = [ln for ln in lines if ln.startswith('stack-digest ')][0].split()[1]
    want = fnv([(n, os.path.getsize(os.path.join(cap, n))) for n in names])
    assert want == old, 'the entry list does not reproduce the map digest (%s against %s)' % (want, old)
    new = fnv([(n, os.path.getsize(os.path.join(copy, n))) for n in names])
    out = [('stack-digest ' + new) if ln.startswith('stack-digest ') else ln for ln in lines]
    open(dst, 'w', encoding='utf-8', newline='\n').write('\n'.join(out))
    print('frames %d, map digest %s (reproduced from the original), copy digest %s' % (len(names), old, new))


if __name__ == '__main__':
    main()
