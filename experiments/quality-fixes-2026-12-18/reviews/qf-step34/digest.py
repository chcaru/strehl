"""Review of qf-step34: the warp map's stack digest (FNV-1a over (name, size) of each placed frame, as
`StackIdentity::from_entries` in crates/strehl-core/src/warpmap.rs), to check a hand-made map will be accepted.

    python -I digest.py <dir> <name> [<name> ...]
"""
import os
import sys

OFFSET, PRIME, MASK = 0xcbf29ce484222325, 0x100000001b3, (1 << 64) - 1


def digest(entries):
    h = OFFSET
    for n, size in entries:
        for b in n.encode() + b'\0' + size.to_bytes(8, 'little') + b'\0':
            h ^= b
            h = (h * PRIME) & MASK
    return h


if __name__ == '__main__':
    d = sys.argv[1]
    names = sys.argv[2:]
    print('%016x' % digest([(n, os.path.getsize(os.path.join(d, n))) for n in names]))
