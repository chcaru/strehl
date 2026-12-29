"""Fit the weights of scripts/bench/asked.py on the ways of asking alone, and say how well they do on ways that they did not see.

    python weights.py

Each way of asking is asked with itself left out, and the weights are those under which the calls that they belong to are likeliest. No
kept question, no set of questions and no answer to one is read. It prints the line for WEIGHTS and writes nothing. The figures come from
five parts: each part is asked under weights that were fitted on the other four. Some 10 seconds, no program and no card.
"""
import os
os.environ.setdefault('OPENBLAS_NUM_THREADS', '4')
os.environ.setdefault('OMP_NUM_THREADS', '4')
import pathlib
import sys

import numpy as np
from scipy.optimize import minimize

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / 'scripts'))
import bench                                                    # noqa: E402, F401
from bench.asked import ENOUGH, OUTSIDE, SIGNS, SURE, Asked                            # noqa: E402

HOLD = 1.                                                       # how hard a weight is held near nothing


def fit(held, right):
    wide = held.reshape(-1, held.shape[2]).std(0) + 1e-9
    held = held / wide

    def cost(w):
        s = held @ w
        p = np.exp(s - s.max(1, keepdims=True))
        p /= p.sum(1, keepdims=True)
        k = np.arange(len(right))
        return (-np.log(p[k, right] + 1e-12).sum() + HOLD * w @ w) / len(right), \
            (np.einsum('qn,qns->s', p, held) - held[k, right].sum(0) + 2 * HOLD * w) / len(right)
    return minimize(cost, np.zeros(held.shape[2]), jac=True, method='L-BFGS-B', options={'maxiter': 300}).x / wide


def chances(held, w):
    s = held @ w
    p = np.exp(s - s.max(1, keepdims=True))
    return p / p.sum(1, keepdims=True)


def main():
    help = sys.modules['bench.help']
    asker = Asked([(name, f'{sentence}, {said}', little) for kind, name, sentence, said, little in help._cards() if kind != 'word'])
    place, same = {n: k for k, n in enumerate(asker.names)}, {}
    for k, (_, way) in enumerate(asker.ways):
        same.setdefault(way, []).append(k)
    asked = [(way, name) for name, some in asker.kept.items() for way in some]
    held = np.stack([asker.held(way, same[way]) for way, _ in asked])
    right, k = np.array([place[name] for _, name in asked]), np.arange(len(asked))
    part, p = np.random.default_rng(1).integers(0, 5, len(asked)), np.zeros(held.shape[:2])
    for n in range(5):
        p[part == n] = chances(held[part == n], fit(held[part != n], right[part != n]))
    of_call = asker.inside[right]
    calls, out = np.where(asker.inside, p, -1), p[:, ~asker.inside].sum(1)
    order = np.argsort(-calls, 1)[:, :3]
    none = (out > calls.max(1)) & (out >= OUTSIDE) | (calls.max(1) < ENOUGH)
    first, three = ((order[:, 0] == right) & ~none)[of_call], ((order == right[:, None]).any(1) & ~none)[of_call]
    sure = (calls.max(1) >= SURE)[of_call] & ~none[of_call]
    print(f'{len(asked)} ways, each left out: of {of_call.sum()} for a call the first name is right for {first.sum()}, one of three for {three.sum()}; '
          f'without a doubt {sure.sum()}, right {first[sure].sum()}; of {(~of_call).sum()} for what the bench does not do {none[~of_call].sum()} are told so; '
          f'the cost is {-np.log(p[k, right] + 1e-12).mean():.3f}')
    print('WEIGHTS:', ', '.join(f'{w:.2f}' for w in fit(held, right)), ' for', ' '.join(SIGNS))


main()
