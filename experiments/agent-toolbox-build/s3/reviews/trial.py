"""trial.py: the author's `tried` and `Hold` in numbers alone, no card. A rule dear only in a band of rows that the first tiles miss."""
FIRST, MOST, SLOW, PLANE = 1 << 16, 2_000_000_000, .25, 4.0


def tried(width, of, cost):
    rows, asked = min(-(-1024 // width), of), []
    while True:
        longest = 0
        for place in range(3):
            row = (of - rows) * place // 2
            t = cost(row, rows); asked.append((t, rows * width))
            longest = max(longest, t)
            if longest >= SLOW: return 'refused', asked
        if rows == of or longest >= SLOW / 4: return longest * of / rows, asked
        rows = min(4 * rows, of)


for name, width, of in (('largest kept window', 1296, 1296), ('a quarter frame, sites of 2400 x 1600', 2400, 1600), ('a whole frame, sites of 4800 x 3200', 4800, 3200)):
    for rate in (1.5e-12, 1e-10):
        for work in (4000,):
            dear = lambda a, n, lo=of // 8, hi=of // 2 - of // 8: max(0, min(a + n, hi) - max(a, lo))
            cost = lambda a, n: width * work * rate * dear(a, n) + 1e-3
            said, asked = tried(width, of, cost)
            most = min(MOST // work, 1 << 30)
            print(f'{name}, {rate:.1e} s a step: trial says {said if isinstance(said, str) else round(said, 3)}; its longest submission {max(asked)[0]:.3f} s of {max(asked)[1]} samples; a strip has {most} at most, {most * work * rate:.3f} s')
