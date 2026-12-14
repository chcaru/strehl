"""Compare the export hashes of the review's identity runs.

  python hashes.py <ident-dir> <out.json>

<ident-dir>/<arm>/<case>.sha are `sha256sum` listings of each run's exports. Arms: `base` (the
example built on the base's strehl-edit), and with the lane's head: `unset`, `off`, junk values
`junk1` (linear_first), `junk2` (LINEAR-FIRST), `junk3` (yes), `on` and `lf` (linear-first).
Exit 0 when every off-like arm equals base file for file, `on` equals `lf`, and with the switch on
every reduced file differs from base while every full-size file equals it.
"""
import json
import pathlib
import sys

root = pathlib.Path(sys.argv[1])


def read(arm, case):
    p = root / arm / f'{case}.sha'
    if not p.exists():
        return None
    out = {}
    for line in p.read_text().splitlines():
        h, name = line.split(maxsplit=1)
        out[name.lstrip('*')] = h
    return out


cases = sorted({p.stem for p in (root / 'base').glob('*.sha')})
ok = True
report = {}
for case in cases:
    base = read('base', case)
    row = {'files': sorted(base)}
    for arm in ('unset', 'off', 'junk1', 'junk2', 'junk3', 'on', 'lf'):
        other = read(arm, case)
        if other is None:
            continue
        same = [n for n in base if other.get(n) == base[n]]
        diff = [n for n in base if other.get(n) != base[n]]
        row[arm] = {'equal': len(same), 'differ': diff}
        if arm in ('unset', 'off', 'junk1', 'junk2', 'junk3'):
            ok &= not diff and set(other) == set(base)
        if arm == 'lf':
            reduced = [n for n in base if n.startswith('r-')]
            full = [n for n in base if n.startswith('f-')]
            ok &= all(n in diff for n in reduced) and not any(n in diff for n in full)
    on, lf = read('on', case), read('lf', case)
    if on is not None and lf is not None:
        row['on_equals_lf'] = on == lf
        ok &= on == lf
    report[case] = row
    print(case, json.dumps({k: v for k, v in row.items() if k != 'files'}))
report['all_ok'] = ok
pathlib.Path(sys.argv[2]).write_text(json.dumps(report, indent=1))
print('all_ok', ok)
sys.exit(0 if ok else 1)
