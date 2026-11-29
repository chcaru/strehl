"""What diffraction alone predicts for the guide's band power against the stack's.

  python diffraction.py [N_eff_stack] [f_stack] [f_guide]

A 2048 x 2048 field with a 1/f amplitude spectrum on the quad grid (one sample = two
photosites = 7.52 um on the A7CR), filtered by the incoherent Airy MTF of each aperture
(lambda 600/535/465 nm), decomposed with the engine's pyramid (REDUCE/EXPAND with the
[1 4 6 4 1]/16 kernel, borders replicated). Prints, per band, the power ratio
guide/stack and the amplitude factor the stack's band carries over the guide's.
N_eff of the stack defaults to 13.1 (measured on the A7CR at the owner's magnification
with the 2x teleconverter at f/5.6); the guide's is that times f_guide / f_stack.
"""

import sys

import numpy as np

K = np.array([1, 4, 6, 4, 1], float) / 16


def reduce(a):
    p = np.pad(a, 2, mode="edge")
    h = sum(K[t] * p[:, t : t + a.shape[1]] for t in range(5))[2:-2, ::2]
    p = np.pad(h, 2, mode="edge")
    return sum(K[t] * p[t : t + a.shape[0], :] for t in range(5))[::2, 2:-2]


def expand(a, shape):
    up = np.zeros(shape)
    up[::2, ::2] = a
    p = np.pad(up, 2, mode="edge")
    h = 2 * sum(K[t] * p[:, t : t + shape[1]] for t in range(5))[2:-2]
    p = np.pad(h, ((2, 2), (0, 0)), mode="edge")
    return 2 * sum(K[t] * p[t : t + shape[0], :] for t in range(5))


def bands(a, n=7):
    out = []
    for _ in range(n):
        r = reduce(a)
        out.append(a - expand(r, a.shape))
        a = r
    return out


def airy(nu, cutoff):
    x = np.clip(nu / cutoff, 0, 1)
    return (2 / np.pi) * (np.arccos(x) - x * np.sqrt(1 - x * x))


def main():
    n_stack = float(sys.argv[1]) if len(sys.argv) > 1 else 13.1
    f_s = float(sys.argv[2]) if len(sys.argv) > 2 else 5.6
    f_g = float(sys.argv[3]) if len(sys.argv) > 3 else 22.0
    n_guide = n_stack * f_g / f_s
    size = 2048
    rng = np.random.default_rng(1)
    fy = np.fft.fftfreq(size)[:, None]
    fx = np.fft.fftfreq(size)[None, :]
    nu = np.hypot(fx, fy)  # cycles per quad px
    spec = np.fft.fft2(rng.standard_normal((size, size))) / np.maximum(nu, 1 / size)
    pitch_quad_um = 7.52
    print(f"N_eff stack {n_stack:.1f}, guide {n_guide:.1f}")
    for name, lam in (("R", 0.600), ("G", 0.535), ("B", 0.465)):
        imgs = {}
        for tag, n in (("stack", n_stack), ("guide", n_guide)):
            cutoff = pitch_quad_um / (lam * n)  # cycles per quad px
            imgs[tag] = bands(np.real(np.fft.ifft2(spec * airy(nu, cutoff))))
        rows = []
        for k, (bs, bg) in enumerate(zip(imgs["stack"], imgs["guide"])):
            m = max(2, 64 >> k)
            c = slice(m, -m)
            ps, pg = (bs[c, c] ** 2).mean(), (bg[c, c] ** 2).mean()
            rows.append(f"{k}: power {pg / ps:.3f} factor {np.sqrt(ps / pg):.3f}")
        print(name, "; ".join(rows))


if __name__ == "__main__":
    main()
