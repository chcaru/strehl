"""qh-code-02 risk check: colour noise inside small glint cores, product smoothing against the guided
prototype (the lane's own functions). A green body with white Gaussian glints (core sigma 0.6 / 1.0 /
2.0 px, peak 20 x the body's green), shot noise sigma^2 = k * signal per channel (k chosen so the body's
green has S/N 60, the record's figure for green). Truth: R - G and B - G of the noiseless picture. Reports
the rms error of R - G and B - G relative to the core's green, in the core (signal over 5 x body) and
on the flat body.

    python -I glint_noise.py <lane chroma.py dir>
"""
import sys

import numpy as np

sys.path.insert(0, sys.argv[1])
import chroma as lane  # noqa: E402

rng = np.random.default_rng(11)
body = np.array([0.05, 0.25, 0.04])
n = 256
yy, xx = np.mgrid[0:n, 0:n]
k = (0.25 / 60) ** 2 / 0.25
for sg in (0.6, 1.0, 2.0):
    core = np.zeros((n, n))
    centres = [(y, x) for y in range(16, n - 16, 32) for x in range(16, n - 16, 32)]
    for (cy, cx) in centres:
        core += np.exp(-0.5 * ((xx - cx - 0.3) ** 2 + (yy - cy + 0.2) ** 2) / sg ** 2)
    truth = body[None, None, :] + (20 * 0.25 * core)[..., None]
    noisy = truth + rng.normal(0, 1, truth.shape) * np.sqrt(k * truth)
    noisy = noisy.astype(np.float32)
    arms = {'raw': noisy, 'product': lane.smooth_chroma(noisy), 'guided': lane.guided(noisy)}
    in_core = truth[..., 1] > 5 * body[1]
    flat = core < 1e-4
    td = np.stack([truth[..., 0] - truth[..., 1], truth[..., 2] - truth[..., 1]], -1)
    line = f'core sigma {sg}: {in_core.sum()} core px |'
    for name, a in arms.items():
        d = np.stack([a[..., 0] - a[..., 1], a[..., 2] - a[..., 1]], -1) - td
        rc = np.sqrt(np.mean((d[in_core] / truth[in_core][:, 1:2]) ** 2))
        rf = np.sqrt(np.mean((d[flat] / truth[flat][:, 1:2]) ** 2))
        bias = np.mean(d[in_core] / truth[in_core][:, 1:2], 0)
        line += f' {name}: core rms {rc:.4f} (bias {bias[0]:+.4f} {bias[1]:+.4f}), body rms {rf:.4f} |'
    print(line)
