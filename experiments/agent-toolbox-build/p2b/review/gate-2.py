"""The verdict of the smoothness script once more, on made numbers. No desktop, no timing.

  python gate-2.py <scripts folder>
"""
import importlib.util
import random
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


def launch(sd=0.2, hitches=0, long=0.0, slower=0.0, drags=6):
    phases = []
    for i in range(6):
        off = rng.gauss(0, sd)
        frames = [8 + off + slower + abs(rng.gauss(0, 1)) for _ in range(100)]
        for at in rng.sample(range(100), hitches if i < drags else 0):
            frames[at] += long
        got = harness.stats(frames)
        phases.append({'name': f'drag {i}', 'latency': got, 'frame_time': got, 'interval': got})
    return phases


def says(sd=0.2, rest=None, **on):
    same = [(launch(sd), launch(sd if rest is None else rest)) for _ in range(3)]
    pairs = [(launch(sd), launch(sd, **on)) for _ in range(5)]
    return smooth.verdict(same, pairs)


for name, on in (('two equal builds', {}), ('two frames of 200 ms in every drag', {'hitches': 2, 'long': 200.0}),
                 ('one frame of 200 ms in one drag of six', {'hitches': 1, 'long': 200.0, 'drags': 1}),
                 ('one frame of 16 ms more in one drag', {'hitches': 1, 'long': 16.0, 'drags': 1}),
                 ('every frame 3 ms slower', {'slower': 3.0}), ('every frame 0.8 ms slower', {'slower': 0.8})):
    code, lines = says(**on)
    print(f'{name}: ends {code}; {lines[-1]}; worse: {sorted({l.split(":")[0][6:] for l in lines if l.startswith("WORSE")})}')
for sd in (0.2, 0.5, 1.0, 2.0):
    got = [says(sd)[0] for _ in range(300)]
    print(f'two equal builds, a drag wandering by {sd} ms, 300 times: no regression {got.count(0)}, regression '
          f'{got.count(1)}, no verdict {got.count(2)}')
got = [says(1.0, hitches=2, long=200.0)[0] for _ in range(300)]
print(f'hitches on a PC that wanders by 1 ms: no regression {got.count(0)}, regression {got.count(1)}, no verdict {got.count(2)}')
