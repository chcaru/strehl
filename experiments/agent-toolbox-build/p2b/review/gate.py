"""What the smoothness script's verdict can and cannot see. Made numbers, no desktop, no timing.

  python gate.py <scripts folder>      (the scripts of 5ce0914a2 or later)
"""
import importlib.util
import random
import statistics
import sys
from pathlib import Path

sys.dont_write_bytecode = True


def load(name):
    spec = importlib.util.spec_from_file_location(name.replace('-', '_'), Path(sys.argv[1]) / f'{name}.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


smooth, harness = load('check-history-smoothness'), load('check-smoothness')
rng = random.Random(1)
FRAMES = 100   # as many as a drag had in a dry run


def arm(sd, hitches=0, long=0.0):
    """One launch: six drags of 100 frames about 8 ms, each launch and drag a little off, some frames late."""
    phases = []
    for i in range(smooth.DRAGS):
        off = rng.gauss(0, sd)
        frames = [8 + off + abs(rng.gauss(0, 1)) for _ in range(FRAMES)]
        for at in rng.sample(range(FRAMES), hitches):
            frames[at] += long
        got = harness.stats(frames)
        phases.append({'name': f'drag {i}', 'latency': got, 'frame_time': got})
    return phases


def verdict(sd, **on):
    pairs = [smooth.more(arm(sd), arm(sd, **on))[('drag', 'frame_time')] for _ in range(5)]
    return statistics.median(pairs)


for hitches in (0, 2, 4, 6):
    middle = verdict(0.1, hitches=hitches, long=200.0)
    print(f'{hitches} frames of 100 late by 200 ms: {middle:+.2f} ms, {"regression" if middle > 1 else "no regression"}')
got = arm(0.1, hitches=2, long=200.0)[0]['frame_time']
print('the harness has it for 2 late frames:', {k: got[k] for k in ('p95_ms', 'p99_ms', 'max_ms', 'over_33ms')})
for sd in (0.2, 0.5, 1.0):
    said = sum(verdict(sd) > 1.0 for _ in range(300))
    print(f'two equal builds, a drag\'s p95 wandering by {sd} ms: called a regression {said / 3:.0f} times in 100')
