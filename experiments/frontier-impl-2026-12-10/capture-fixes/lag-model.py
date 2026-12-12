"""Lag of a serial checker under the rig's load, sustained over a long stack (DERIVED).

The rig's step 8 pattern repeats: every two planes, a plane with a two-group highlight
ladder and a plain plane, taken at the rig's times (22.69 s a pair). The checker takes
the rig's four logged durations in turn (7.26, 2.76, 8.88, 11.16 s), starts a group
1.2 s after it is taken (its RAWs on the PC), and its verdict arrives 0.5 s after.

FIFO: groups in the order taken (the checker today).
Base first: when the checker is free, it takes the oldest base group whose RAWs are on
the PC, else the oldest highlight group (not pre-emptive).
"""
import sys

PAIR = [0.00, 4.08, 8.10, 15.39]   # base (ladder plane), highlight, highlight, base (plain)
PERIOD = 22.69
TOOK = [7.26, 2.76, 8.88, 11.16]
BASE = [True, False, False, True]
DURABLE, RELAY = 1.2, 0.5


def groups(pairs):
    out = []
    for p in range(pairs):
        for k in range(4):
            out.append((p * PERIOD + PAIR[k], TOOK[k], BASE[k], 2 * p + (0 if k < 3 else 1) + 1))
    return out


def fifo(gs):
    end, lags = 0.0, []
    for at, took, base, plane in gs:
        start = max(at + DURABLE, end)
        end = start + took
        if base:
            lags.append((plane, end + RELAY - at))
    return lags


def base_first(gs):
    waiting = list(range(len(gs)))
    t, lags = 0.0, []
    while waiting:
        ready = [i for i in waiting if gs[i][0] + DURABLE <= t]
        if not ready:
            t = min(gs[i][0] + DURABLE for i in waiting)
            continue
        bases = [i for i in ready if gs[i][2]]
        i = bases[0] if bases else ready[0]
        waiting.remove(i)
        t += gs[i][1]
        if gs[i][2]:
            lags.append((gs[i][3], t + RELAY - gs[i][0]))
    return sorted(lags)


pairs = int(sys.argv[1]) if len(sys.argv) > 1 else 40
gs = groups(pairs)
for name, lags in (("fifo", fifo(gs)), ("base first", base_first(gs))):
    over15 = [p for p, l in lags if l > 15.0]
    over60 = [p for p, l in lags if l > 60.0]
    worst = max(l for _, l in lags)
    print(f"{name:10s}: base-check lag plane 2 {dict(lags)[2]:.1f} s; worst {worst:.1f} s; "
          f"first plane past 15 s: {over15[0] if over15 else None}; "
          f"first plane past 60 s: {over60[0] if over60 else None}")
work = sum(TOOK)
base_work = TOOK[0] + TOOK[3]
print(f"checker work a pair {work:.2f} s (base {base_work:.2f} s) against {PERIOD:.2f} s of capture")
