"""The bench's own `Steady`, looked at once a second on a planted clock. The job's memory is the real render's trace of 2026-12-27 (keeper's watch, each 10 s). The guard is the bench's: under 3 GB, twice a second.
Another program takes BURST GB for LAST seconds each PERIOD seconds. Asked for every phase between the wait's begin and the bursts."""
import sys, collections; from unittest import mock
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/tb-review-wholejobs2/scripts/bench'); import pace
Cost = collections.namedtuple('Cost', 'private room free least'); T = [2.7, 26.1, 9.5, 26.5, 27.3, 26.7, 28.5, 28.8, 29.5, 30.6, 30.0, 16.1]
def job(t): k = t / 10; i = int(k); return 0 if i >= len(T) else T[i]
def one(rest, private, burst, last, period, phase, once=None, ramp=0, limit=4 * 3600):
    def other(t):
        if once is not None: s = t + phase - once; on = 0 <= s < last
        else: s = (t + phase) % period; on = s < last
        return 0 if not on else burst * min(1, s / ramp) if ramp else burst
    at = [0.]; c = Cost(private, private + 8, 27, private + 3); s = pace.Steady(c); near = 0
    with mock.patch.object(pace.time, 'monotonic', lambda: at[0]), mock.patch.object(pace, 'available', lambda: 60.):
        while at[0] < limit:
            with mock.patch.object(pace, 'room', lambda: (rest - other(at[0]), 72.)): s.look(); lacks = s.short()
            near = 0 if lacks else near + 1
            if near >= 13: break                            # ten looks before the sign, three before the start
            at[0] += 1
        else: return None, None, None
    began, low, h = at[0], 99, 0
    while h < 120:
        left = rest - other(began + h) - job(h); low = min(low, left)
        if left < 3: return began, low, 'ended'
        h += .5
    return began, low, 'whole'
def table(name, **k):
    period = k.get('period') or 1800; out = [one(phase=p, **k) for p in range(0, period, 20)]
    ran = [o for o in out if o[0] is not None]
    print(f'{name}: starts in {len(ran)} of {len(out)}' + (f', after {min(o[0] for o in ran) / 60:.0f} to {max(o[0] for o in ran) / 60:.0f} min; ended by the guard {sum(o[2] == "ended" for o in ran)} ({100 * sum(o[2] == "ended" for o in ran) / len(ran):.0f} %); lowest room {min(o[1] for o in ran):.1f} GB' if ran else ''), flush=True)
if __name__ == '__main__':
  pass
for rest, private, w in () if __name__ != '__main__' else ((38.1, 34., 'first fill, table 34'), (38.1, 32.7, 'learnt 30.7')):
    print(f'--- {w}, the PC at rest promises {rest}')
    for b in (1.4, 4, 8):
        for per in (180, 420): table(f'{b} GB for 60 s every {per // 60} min', rest=rest, private=private, burst=b, last=60, period=per)
    table('4 GB once, 20 min on', rest=rest, private=private, burst=4, last=60, period=None, once=1200)
