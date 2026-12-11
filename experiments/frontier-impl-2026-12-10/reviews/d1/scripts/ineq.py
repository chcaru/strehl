"""Search for f32 colours with no negative channel whose luminance, computed as the desktop computes it,
is below blue's weight times the largest channel. sRGB form: 0.2126 r + 0.7152 g + 0.0722 b (left to right).
P3/Rec.2020 form: g + kr (r - g) + kb (b - g) (left to right). numpy float32 rounds each op like Rust f32."""
import numpy as np

f = np.float32
spaces = {
    'srgb': None,
    'p3': (f(0.228975), f(0.079287)),
    'rec2020': (f(0.2627), f(0.0593)),
}
rng = np.random.default_rng(1)
N = 4_000_000


def lum(space, r, g, b):
    if spaces[space] is None:
        return (f(0.2126) * r + f(0.7152) * g) + f(0.0722) * b
    kr, kb = spaces[space]
    return (g + kr * (r - g)) + kb * (b - g)


def kb_of(space):
    return f(0.0722) if spaces[space] is None else spaces[space][1]


for space in spaces:
    kb = kb_of(space)
    worst = 0
    found = 0
    for trial in range(25):
        # Largest channel b (or r or g) in a wide range; the others tiny relative to it, zero, or ulp-scale.
        big = (10.0 ** rng.uniform(-30, 6, N)).astype(f)
        scale = (10.0 ** rng.uniform(-12, 0, N)).astype(f)
        o1 = (big * scale * rng.uniform(0, 1, N).astype(f)).astype(f)
        o2 = (big * scale * rng.uniform(0, 1, N).astype(f) * (rng.uniform(0, 1, N) < 0.5)).astype(f)
        # ulp-scale companions
        ulp = np.spacing(big)
        o1 = np.where(rng.uniform(0, 1, N) < 0.3, (ulp * rng.uniform(0, 4, N)).astype(f), o1)
        for perm in ((o1, o2, big), (big, o1, o2), (o1, big, o2), (o2, o1, big)):
            r, g, b = (np.asarray(x, f) for x in perm)
            m = np.maximum(np.maximum(r, g), b)
            L = lum(space, r, g, b)
            floor = kb * m
            bad = L < floor
            found += int(bad.sum())
            if bad.any():
                i = np.nonzero(bad)[0][0]
                worst = (float(r[i]), float(g[i]), float(b[i]), float(L[i]), float(floor[i]))
    print(space, 'counterexamples', found, 'example', worst)
