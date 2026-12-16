"""Lane step-pair: listings (relative path, size, modification time ns) of the places this lane must not change.

    python -I listing.py snap <out.json>
    python -I listing.py diff <before.json> <after.json>

Places: the five night-7 capture folders (read only), the owner's engine cache %LOCALAPPDATA%\\strehl, and
D:\\StrehlCaptures (the owner's library). Nothing is opened for writing.
"""
import json
import os
import pathlib
import sys

CAPS = pathlib.Path('C:/strehl-scratch/impl/rig/caps/night7')
PLACES = [CAPS / n for n in ('calibration', 'stack-1797418181422-52011', 'stack-1797419796505-52011',
                             'stack-1797422515933-52011', 'stack-1797424137435-52011', 'stack-1797425524828-52011')]
PLACES += [pathlib.Path(os.environ['LOCALAPPDATA']) / 'strehl', pathlib.Path('D:/StrehlCaptures')]


def snap():
    out = {}
    for d in PLACES:
        rows = {}
        if d.exists():
            for p in d.rglob('*'):
                try:
                    st = p.stat()
                except OSError:
                    continue
                rows[str(p.relative_to(d))] = [st.st_size, st.st_mtime_ns]
        out[str(d)] = rows
    return out


if __name__ == '__main__':
    if sys.argv[1] == 'snap':
        s = snap()
        pathlib.Path(sys.argv[2]).write_text(json.dumps(s))
        print({k: len(v) for k, v in s.items()})
    else:
        a = json.loads(pathlib.Path(sys.argv[2]).read_text())
        b = json.loads(pathlib.Path(sys.argv[3]).read_text())
        bad = 0
        for k in sorted(set(a) | set(b)):
            ra, rb = a.get(k, {}), b.get(k, {})
            added = sorted(set(rb) - set(ra))
            gone = sorted(set(ra) - set(rb))
            changed = sorted(p for p in set(ra) & set(rb) if ra[p] != rb[p])
            bad += len(added) + len(gone) + len(changed)
            print('%s: %d files; added %d, removed %d, changed %d %s' % (
                k, len(rb), len(added), len(gone), len(changed), (added + gone + changed)[:10]))
        print('UNCHANGED' if bad == 0 else 'CHANGED %d' % bad)
        sys.exit(0 if bad == 0 else 1)
