"""Review of lane capture-fixes: the HOST's rule (Retakes::late / read_progress) applied to the lane's own
checker model (lag-model.py's groups and durations, base first and FIFO), not only the 60 s bound.

Host reads: once at the start of each plane (before its base group), as `due_retakes(.., wait: false)`.
At a read, for each owed base group in order: its verdict in -> seen, progress = now. Not in and under 15 s: wait.
60 s or more: off. Otherwise read_progress: every group taken under 60 s ago that is not seen, not owed and not
reacting, whose verdict is in, is seen (progress = now); then awaited if progress within 15 s, else off.
Then the reactions (the shorter highlight group of each ladder, `reacting`): a verdict in is seen (progress).

    python -I host-rule-sim.py <pairs> [scale]
scale multiplies the checker's durations (1.0 = the lane's model).
"""
import sys

PAIR = [0.00, 4.08, 8.10, 15.39]
PERIOD = 22.69
TOOK = [7.26, 2.76, 8.88, 11.16]
BASE = [True, False, False, True]
REACT = [False, False, True, False]
DURABLE, RELAY = 1.2, 0.5
WAIT, BEHIND = 15.0, 60.0

pairs = int(sys.argv[1]) if len(sys.argv) > 1 else 50
scale = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0
gs = []
for p in range(pairs):
    for k in range(4):
        gs.append(dict(name=f"p{p}k{k}", at=p * PERIOD + PAIR[k], took=TOOK[k] * scale, base=BASE[k],
                       react=REACT[k], plane=2 * p + (0 if k < 3 else 1) + 1))


def checker(order):
    waiting = list(range(len(gs)))
    t = 0.0
    while waiting:
        ready = [i for i in waiting if gs[i]["at"] + DURABLE <= t]
        if not ready:
            t = min(gs[i]["at"] + DURABLE for i in waiting)
            continue
        if order == "base":
            bases = [i for i in ready if gs[i]["base"]]
            i = bases[0] if bases else ready[0]
        else:
            i = ready[0]
        waiting.remove(i)
        t += gs[i]["took"]
        gs[i]["arrives"] = t + RELAY


def host():
    reads = sorted({g["at"] - 0.01 for g in gs if g["base"]})
    seen, owed, reacting = set(), [], []
    progress, worst_late = None, 0.0
    for T in reads:
        taken = [g for g in gs if g["at"] < T]
        for g in taken:
            if g["base"] and g["name"] not in seen and g not in owed:
                owed.append(g)
            if g["react"] and g["name"] not in seen and g not in reacting:
                reacting.append(g)
        for g in list(owed):
            if g["arrives"] <= T:
                owed.remove(g)
                seen.add(g["name"])
                progress = T
                continue
            waited = T - g["at"]
            if waited < WAIT:
                continue
            if waited >= BEHIND:
                return f"OFF at plane {g['plane']} (read {T:.1f} s): more than 60 s behind"
            for h in taken:
                if (T - h["at"] < BEHIND and h["name"] not in seen and h not in owed and h not in reacting
                        and h["arrives"] <= T):
                    seen.add(h["name"])
                    progress = T
            if progress is not None and T - progress < WAIT:
                worst_late = max(worst_late, waited)
                continue
            last = "never" if progress is None else f"{T - progress:.1f} s before"
            return (f"OFF at plane {g['plane']} (read {T:.1f} s): its check {waited:.1f} s late, "
                    f"the last new check seen {last}, though the checker was working")
        for g in list(reacting):
            if g["arrives"] <= T:
                reacting.remove(g)
                seen.add(g["name"])
                progress = T
            elif T - g["at"] >= BEHIND:
                reacting.remove(g)
    return f"stays on through {len(reads)} planes; worst base check awaited {worst_late:.1f} s"


for order in ("fifo", "base"):
    checker(order)
    print(f"{order:5s} scale {scale}: {host()}")
