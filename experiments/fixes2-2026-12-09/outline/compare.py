"""Outline lane: compare two renders' TIFFs. Prints the sha256 of each file, and the sha256 with the
TIFF Software tag's build identity ("strehl <version> (<commit>)") blanked, and the byte offsets
that differ (at most 20). result.tiff carries the build's commit in its Software tag, so two builds
of different commits never give the same file hash even when every pixel is the same.

  python compare.py <render dir A> <render dir B> [file ...]   (default: master.tiff result.tiff)
"""
import hashlib
import pathlib
import re
import sys

BUILD = re.compile(rb'strehl [0-9A-Za-z.\-]+ \([0-9a-f]{7,40}(?:-dirty)?\)')


def blanked(data):
    return BUILD.sub(lambda m: b'#' * len(m.group(0)), data)


a_dir, b_dir = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
for name in sys.argv[3:] or ['master.tiff', 'result.tiff']:
    a, b = (a_dir / name).read_bytes(), (b_dir / name).read_bytes()
    full = [hashlib.sha256(x).hexdigest() for x in (a, b)]
    tagless = [hashlib.sha256(blanked(x)).hexdigest() for x in (a, b)]
    if len(a) != len(b):
        diff = 'lengths differ'
    else:
        diff, step = [], 1 << 20
        for at in range(0, len(a), step):
            if a[at:at + step] != b[at:at + step]:
                diff += [at + i for i in range(min(step, len(a) - at)) if a[at + i] != b[at + i]]
                if len(diff) >= 20:
                    break
        diff = diff[:20]
    print(f'{name}: A {full[0]}  B {full[1]}  identical={full[0] == full[1]}')
    print(f'{name}: build tag blanked A {tagless[0]}  B {tagless[1]}  identical={tagless[0] == tagless[1]}')
    print(f'{name}: first differing offsets {diff}')
