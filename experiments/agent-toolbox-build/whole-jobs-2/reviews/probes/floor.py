"""A stack that truly takes TRUE GB, forecast at 24 by a bad record of the same kind; nobody else moves. How low before the guard has ended it?"""
T = [2.7, 26.1, 9.5, 26.5, 27.3, 26.7, 28.5, 28.8, 29.5, 30.6, 30.0, 16.1]
for true in (30, 34, 40, 48):
    for over in (3, 7, 11):
        worst, when, n = 99, None, 0
        for phase in range(10):
            dead = None; low = 99
            for k in range(1100):
                t = k / 10; i = int(t // 10); f = t / 10 - i; mine = (T[i] + f * (T[i + 1] - T[i])) * true / 30.6
                if dead is None: low = min(low, 24 + over - mine)
                elif t > dead + .3: break
                else: low = min(low, 24 + over - mine)
                if dead is None and k % 5 == phase % 5 and 24 + over - mine < 3: dead = t
            if low < worst: worst, when = low, dead
        print(f'takes {true}, room {24 + over}: lowest {worst:.1f}', 'ended at %.0f s' % when if when else 'runs to its end')
