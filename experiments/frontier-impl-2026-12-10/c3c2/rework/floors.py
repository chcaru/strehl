"""Lane c3c2 rework: fit the probe's error floors on held-in same-exposure
pairs and check them on held-out pairs (scratch; copied into the record).

Input: ROW lines of `c3c2-rework-scratch consecutive` (zero floors: k, se,
ms are the tiles' and the members' parts). Truth for a same-exposure pair:
kept 1, s2 0, flat 0.
"""
import math
import re
import sys


def rows(path):
    out = []
    for line in open(path, encoding="utf-8"):
        if not line.startswith("ROW ") or "refused" in line:
            continue
        tag = line.split()[1]
        kv = dict(re.findall(r"(\w+) ([-+0-9.eE]+|NaN|nan)", line.split("|")[0]))
        d = {k: float(v) for k, v in kv.items()}
        d["tag"] = tag
        out.append(d)
    return out


def z(d, key, se, ms, floor, truth):
    v = d[key]
    e = math.sqrt(d[se] ** 2 + d[ms] ** 2 + floor**2)
    return (v - truth) / e


def fit_floor(rs, key, se, ms, truth):
    """The floor at which the mean z^2 over rs is 1 (0 if already below)."""
    def mz2(f):
        return sum(z(d, key, se, ms, f, truth) ** 2 for d in rs) / len(rs)

    if mz2(0.0) <= 1.0:
        return 0.0
    lo, hi = 0.0, 1.0
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if mz2(mid) > 1.0:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def coverage(rs, key, se, ms, floor, truth):
    zs = [abs(z(d, key, se, ms, floor, truth)) for d in rs]
    n2 = sum(1 for v in zs if v <= 2.0)
    return n2, len(zs), max(zs)


def main():
    rs = rows(sys.argv[1])
    pair = lambda d: int(d["tag"].split(":")[1].split(",")[0])
    even = [d for d in rs if pair(d) % 2 == 0]
    odd = [d for d in rs if pair(d) % 2 == 1]
    specs = [
        ("B1 kept", "k1", "se1", "ms1", 1.0),
        ("B2 kept", "k2", "se2", "ms2", 1.0),
        ("s2", "s2", "s2e0", "s2m", 0.0),
        ("flat", "flat", "fe0", "fm", 0.0),
    ]
    print(f"{len(rs)} pairs: {len(even)} held in (even first index), {len(odd)} held out")
    for name, key, se, ms, truth in specs:
        if key == "s2":
            # s2e0 already holds the tiles and the members (root sum).
            se_, ms_ = "s2e0", "zero"
        elif key == "flat":
            se_, ms_ = "fe0", "zero"
        else:
            se_, ms_ = se, ms
        for d in rs:
            d["zero"] = 0.0
        f_in = fit_floor(even, key, se_, ms_, truth)
        f_all = fit_floor(rs, key, se_, ms_, truth)
        sd = math.sqrt(sum((d[key] - truth) ** 2 for d in rs) / len(rs))
        c0 = coverage(rs, key, se_, ms_, 0.0, truth)
        ci = coverage(even, key, se_, ms_, f_in, truth)
        co = coverage(odd, key, se_, ms_, f_in, truth)
        ca = coverage(rs, key, se_, ms_, f_in, truth)
        print(
            f"{name}: rms departure {sd:.4f}; no floor: {c0[0]}/{c0[1]} within 2 sigma (largest |z| {c0[2]:.1f}); "
            f"floor fitted on the held-in pairs {f_in:.4f} (on all {f_all:.4f}): held in {ci[0]}/{ci[1]}, "
            f"held out {co[0]}/{co[1]} (largest |z| {co[2]:.1f}), all {ca[0]}/{ca[1]}"
        )
    if len(sys.argv) > 2:
        floors = [float(v) for v in sys.argv[2].split(",")]
        print(f"with the floors set in the code {floors}:")
        for (name, key, se, ms, truth), f in zip(specs, floors):
            se_, ms_ = (se, ms) if key in ("k1", "k2") else ((("s2e0" if key == "s2" else "fe0")), "zero")
            ca = coverage(rs, key, se_, ms_, f, truth)
            co = coverage(odd, key, se_, ms_, f, truth)
            print(f"  {name}: all {ca[0]}/{ca[1]} within 2 sigma, held out {co[0]}/{co[1]}, largest |z| {ca[2]:.1f}")


if __name__ == "__main__":
    main()


def scan(path):
    """Coverage against the floor, held-in (even) and held-out (odd)."""
    rs = rows(path)
    for d in rs:
        d["zero"] = 0.0
    pair = lambda d: int(d["tag"].split(":")[1].split(",")[0])
    even = [d for d in rs if pair(d) % 2 == 0]
    odd = [d for d in rs if pair(d) % 2 == 1]
    specs = [
        ("B1", "k1", "se1", "ms1", 1.0, [0.003, 0.004, 0.005, 0.006, 0.007, 0.008]),
        ("B2", "k2", "se2", "ms2", 1.0, [0.012, 0.016, 0.020, 0.024, 0.028, 0.032]),
        ("s2", "s2", "s2e0", "zero", 0.0, [0.008, 0.010, 0.012, 0.014, 0.016, 0.018, 0.020]),
        ("flat", "flat", "fe0", "zero", 0.0, [0.0, 0.002, 0.004]),
    ]
    for name, key, se, ms, truth, fl in specs:
        for f in fl:
            ci = coverage(even, key, se, ms, f, truth)
            co = coverage(odd, key, se, ms, f, truth)
            ca = coverage(rs, key, se, ms, f, truth)
            bad = [d["tag"].split(":")[1] for d in rs if abs(z(d, key, se, ms, f, truth)) > 2]
            print(f"{name} floor {f:.3f}: held in {ci[0]}/{ci[1]}, held out {co[0]}/{co[1]}, all {ca[0]}/{ca[1]}; outside: {' '.join(bad)}")


if __name__ == "__main__" and len(sys.argv) > 3 and sys.argv[3] == "scan":
    scan(sys.argv[1])
