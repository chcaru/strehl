"""Review of lane restore-gear: list every capture folder's gear and focus range from its manifest (read only).

  python scan_caps.py > scan.txt

Prints: folder, start time, f-number, lens, four-shot shots, focus min..max, planes, kind. Only folders with at least
5 planes (stacks, not single probes). Used to look for two different subjects at one gear and focus position.
"""
import json
import pathlib
import sys
import time

ROOTS = [pathlib.Path(p) for p in (
    'D:/StrehlCaptures', 'C:/strehl-scratch/frontier/caps', 'C:/strehl-scratch/impl/rig/caps',
    'C:/strehl-scratch/impl/rig/caps/day2')]


def fnum(m):
    try:
        return m['initial_status']['properties']['FNumber']['value'] / 100.0
    except Exception:
        return None


def main():
    for root in ROOTS:
        if not root.exists():
            continue
        for d in sorted(root.iterdir()):
            mf = d / 'manifest.json'
            if not mf.is_file():
                continue
            try:
                m = json.loads(mf.read_text(encoding='utf-8'))
            except Exception as e:
                print(d, 'unreadable', e)
                continue
            fp = m.get('focus_positions') or []
            if len(fp) < 5:
                continue
            ms = int(d.name.split('-')[1]) / 1000.0
            lens = m.get('lens', {}) if isinstance(m.get('lens'), dict) else m.get('lens')
            print('%s | %s | f/%s | shots %s | focus %d..%d | planes %d | %s | %s' % (
                d, time.strftime('%Y-%m-%d %H:%M', time.localtime(ms)), fnum(m),
                m.get('camera', {}).get('pixel_shift_shots'), min(fp), max(fp), len(fp), m.get('capture_kind'),
                json.dumps(lens)[:80] if lens else ''))
            sys.stdout.flush()


if __name__ == '__main__':
    main()
