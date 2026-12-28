from steady import *
s = pace.Steady(Cost(34., 42., 27., 37.)); at = [0.]
def go(seq):
    s.looks.clear(); at[0] = 0
    with mock.patch.object(pace.time, 'monotonic', lambda: at[0]), mock.patch.object(pace, 'available', lambda: 60.):
        for sec, v in seq:
            for _ in range(sec):
                at[0] += 1
                with mock.patch.object(pace, 'room', lambda: (v, 72.)): s.look()
        return round(s.asks()[0], 1)
print('a burst of 8 that was on when the wait began, over after a minute; five minutes on it asks', go([(60, 30.), (245, 38.)]))
print('the same burst one minute later (its beginning was seen)', go([(5, 38.), (60, 30.), (240, 38.)]), '; and six minutes after its beginning', go([(5, 38.), (60, 30.), (310, 38.)]))
