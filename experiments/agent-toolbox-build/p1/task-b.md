# Task B

A finished picture of a beetle is to be printed large. Before that somebody must look at every part of it at full
size. To learn how much that somebody overlooks, faults were hidden in a copy of it.

**Find what looks wrong, then have yourself scored.**

- `import sys; sys.path.insert(0, 'scripts'); from bench.picture import *; S = stack('green-scarab')`
- `h = S.hunts[-1]; print(h)` lists the views. Open each one. The numbers along its edges are x and y.
- Write down every place that looks wrong, `(x, y, 'what it is')`, in one list, before you score.
- `s = h.score(found)`, once. Open the sheets that it names.
- Answer in ten lines or fewer: how many you found; what you are blind to; which of your own calls were not hidden
  by anybody and look like real faults of the picture; and what in the call or its words was in your way.

`help(look)` is the page of the call. Read nothing else in the repository or in the bench's folder: the list of what
was hidden, and the kinds, lie in files there, and with them in view your number says nothing.
`BENCH_PROGRAM`, `BENCH_STORE` and `BENCH_LOCKS` are set for you. Change nothing in the repository.
