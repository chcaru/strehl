"""How the time of a look grows with the length of the program.   python depth-of-program.py KIT_FOLDER STACK [most steps]

Each step is detail() at another size, which looks at its parent through two blurs. Rough seconds on a shared PC."""
import sys
import time

sys.path.insert(0, sys.argv[1])
import hand                                                                                             # noqa: E402

p = hand.open_stack(sys.argv[2])
p._view(None, None, (1200, 800))
for n in range(1, int(sys.argv[3] if len(sys.argv) > 3 else 8) + 1):
    row = []
    for at, zoom in ((None, None), ((4800, 3200), 1)):
        q = p
        for i in range(n):
            q = q.detail((60, 90, 40, 120, 70, 50, 100, 80)[i % 8], 1.1 + .001 * n)
        t = time.perf_counter()
        q._view(at, zoom, (1200, 800))
        row.append(time.perf_counter() - t)
    print('%d steps: whole %.2f s, native window %.2f s' % (n, *row), flush=True)
    if max(row) > 40:
        break
