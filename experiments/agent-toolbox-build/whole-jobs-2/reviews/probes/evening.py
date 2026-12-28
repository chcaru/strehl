"""The real evening of 2026-12-26: 81 looks, one a minute, of what this PC could promise beside the other build. Where would the rule have begun, and what came in the next three minutes? One look a minute sees less than the bench's one a second."""
import re, sys, collections; from unittest import mock
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/tb-review-wholejobs2/scripts/bench'); import pace
r = [37.7,34.4,34.4,38.4,38.2,37.7,37.6,37.3,32.7,32.7,38.1,34.4,34.4,35.2,37.8,33.6,33.9,38.9,37.2,38.1,38.2,32.7,33.5,38.7,37.9,38.7,33.8,33.5,37.9,36.4,38.4,33.9,39.1,39.2,39.2,39.1,39.1,38.7,38.7,39.1,37.8,37.4,37.0,36.1,38.3,33.9,33.9,33.9,35.7,32.8,25.0,28.7,11.3,1.5,6.5,14.2,14.0,20.6,20.6,24.7,19.7,8.9,16.4,23.5,24.1,32.9,23.5,29.5,25.5,25.1,29.2,25.2,29.6,29.3,25.8,28.5,29.2,29.1,28.8,29.1,25.0]     # from the reader's transcript, for the log is gone; three looks that were not printed repeat the one before
C = collections.namedtuple('C', 'private room free least')
for private in (34., 32.7):
    at = [0.]; s = pace.Steady(C(private, private + 8, 27, private + 3)); starts = []
    with mock.patch.object(pace.time, 'monotonic', lambda: at[0]), mock.patch.object(pace, 'available', lambda: 60.):
        for k, v in enumerate(r):
            for sec in range(60):                       # held at the minute's figure
                at[0] += 1
                with mock.patch.object(pace, 'room', lambda: (v, 72.)): s.look(); ok = not s.short()
            if ok: starts.append(k)
    print(f'forecast {private}: {len(r)} minutes, begins could be at', [(k, r[k], 'then', r[k + 1:k + 4], 'left beside 30.6 GB', round(min(r[k + 1:k + 4] or [0]) - 30.6, 1)) for k in starts])
