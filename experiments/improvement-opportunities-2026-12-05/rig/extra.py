"""Two further rig runs for the improvement-opportunities survey (2026-12-05).

  python extra.py sharp       through-focus sweeps of the lit body at f/5.6 (2.5 s), f/8 (5 s),
                              f/11 (10 s) and f/5.6 again: is the lens sharper stopped down?
  python extra.py sharp2      the same over 250 units at f/5.6, f/6.3 (3.2 s), f/7.1 (4 s), f/8 and
                              f/5.6 again: more tiles, and where the gain begins
  python extra.py shutterab   at one glint-rich position: single shots, four-shot groups and
                              single shots again, all at 1/30 s: is the row-dependent motion in
                              single shots too (the same shutter) or only in four-shot members?

Every run is a `survey` capture (never followed, stacked or listed) appended to series.jsonl; the
aperture is put back to f/5.6 at the end and on failure.
"""
import sys

import twins
from rig import bench, note, settled

SHARP_POSITIONS = list(range(20150, 20251, 5))          # 21 planes, 5 units apart
AB_POSITION = 20469                                      # most glints in the 2026-12-02 scarab stack
S_2500, S_5000, S_10000, S_30TH = 1638410, (50 << 16) | 10, (100 << 16) | 10, 65566


def aperture(f):
    settled()
    bench.cmd('aperture', f_number=f)
    s = settled()
    note({'label': 'aperture', 'f_number': f, 'read': (s.get('exposure') or {}).get('f_number')})


def sharp():
    try:
        for label, f, shutter in (('sharp-f56-a', 560, S_2500), ('sharp-f8', 800, S_5000),
                                  ('sharp-f11', 1100, S_10000), ('sharp-f56-b', 560, S_2500)):
            aperture(f)
            twins.run(label, SHARP_POSITIONS, shutters=[shutter] * len(SHARP_POSITIONS))
    finally:
        aperture(560)


SHARP2_POSITIONS = list(range(20150, 20401, 10))        # 26 planes, 10 units apart: the peak is about 68 units wide
S_3200, S_4000 = (32 << 16) | 10, (40 << 16) | 10


def sharp2():
    """A wider sweep in third-stops: where between f/5.6 and f/8 does the gain begin?"""
    try:
        for label, f, shutter in (('sharp2-f56-a', 560, S_2500), ('sharp2-f63', 630, S_3200), ('sharp2-f71', 710, S_4000),
                                  ('sharp2-f8', 800, S_5000), ('sharp2-f56-b', 560, S_2500)):
            aperture(f)
            twins.run(label, SHARP2_POSITIONS, shutters=[shutter] * len(SHARP2_POSITIONS))
    finally:
        aperture(560)


def shutterab():
    twins.run('ab-single-a', [AB_POSITION] * 40, shots=1, shutters=[S_30TH] * 40)
    twins.run('ab-four', [AB_POSITION] * 10, shots=4, shutters=[S_30TH] * 10)
    twins.run('ab-single-b', [AB_POSITION] * 40, shots=1, shutters=[S_30TH] * 40)
    settled()
    bench.cmd('pixel_shift', shots=1)
    settled()


if __name__ == '__main__':
    for what in sys.argv[1:]:
        {'sharp': sharp, 'sharp2': sharp2, 'shutterab': shutterab}[what]()
