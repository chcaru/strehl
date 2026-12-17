"""Cross-predict stored stack sizes from the measured per-shutter sizes.

Input: the JSON written by stored_sizes.py. For each pair (source run,
target run): the target's RAW count per shutter (its own journal) priced at
the source's mean stored size at the same exposure below its base (the
longest shutter), linear in stops between the source's points and held at
its ends. Compared with the plain rules: (old) the source's mean per RAW
times the base RAWs only (planes x shots, highlight groups left out), and
(mean) the source's mean per RAW times every RAW.
"""
import json
import math
import sys

SHUTTER_UNIT = 65536


def seconds(code):
    # Sony shutter codes: numerator in the high 16 bits, denominator low.
    num, den = code >> 16, code & 0xFFFF
    return num / den if den else None


def points(run):
    by = run["stored_by_shutter"]
    codes = [int(k.split()[1]) for k in by]
    base = max(codes, key=seconds)
    pts = sorted(
        (math.log2(seconds(base) / seconds(c)), by["shutter %d" % c]["mean"]) for c in codes
    )
    return base, pts


def at(pts, d):
    if d <= pts[0][0]:
        return pts[0][1]
    if d >= pts[-1][0]:
        return pts[-1][1]
    for (d0, v0), (d1, v1) in zip(pts, pts[1:]):
        if d0 <= d <= d1:
            return v0 + (v1 - v0) * (d - d0) / (d1 - d0)
    return pts[-1][1]


def main():
    runs = json.load(open(sys.argv[1], encoding="utf-8"))
    names = [r["folder"].split("\\")[-2] + "/" + r["folder"].split("\\")[-1][-19:] for r in runs]
    rows = []
    for si, src in enumerate(runs):
        _, pts = points(src)
        mean = src["stored"]["mean"]
        for ti, tgt in enumerate(runs):
            tbase, _ = points(tgt)
            stored = tgt["stored"]["sum"]
            by_kind = 0.0
            base_raws = 0
            for k, v in tgt["stored_by_shutter"].items():
                c = int(k.split()[1])
                d = math.log2(seconds(tbase) / seconds(c))
                by_kind += v["n"] * at(pts, d)
                if c == tbase:
                    base_raws = v["n"]
            rows.append({
                "source": names[si],
                "target": names[ti],
                "stored_gb": stored / 1e9,
                "by_kind_gb": by_kind / 1e9,
                "by_kind_ratio": by_kind / stored,
                "mean_all_gb": mean * tgt["raws"] / 1e9,
                "mean_all_ratio": mean * tgt["raws"] / stored,
                "old_base_only_gb": mean * base_raws / 1e9,
                "old_base_only_ratio": mean * base_raws / stored,
            })
    for r in rows:
        print("%-28s -> %-28s stored %6.2f  by-kind %6.2f (%.3f)  mean-all %6.2f (%.3f)  old %6.2f (%.3f)" % (
            r["source"], r["target"], r["stored_gb"], r["by_kind_gb"], r["by_kind_ratio"],
            r["mean_all_gb"], r["mean_all_ratio"], r["old_base_only_gb"], r["old_base_only_ratio"]))
    for r in runs:
        print(names[runs.index(r)], "points (stops below base, mean MB):",
              [(round(d, 2), round(v / 1e6, 2)) for d, v in points(r)[1]])


if __name__ == "__main__":
    main()
