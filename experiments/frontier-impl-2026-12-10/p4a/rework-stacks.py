"""Lane p4a rework: the window measurement on the real stacks.

  python rework-stacks.py PROBE_DIR C3C2_PLACEMENTS

PROBE_DIR holds `p4a-windows-probe` outputs: `it-<stack>.json` (the plan's
settings, iterated estimator) for the product stack and the four dense
chunks, and `bl-<stack>.json` (`P4A_ESTIMATOR=block`: the one-step block
estimator on the same windows) for the product stack and dense chunk a.
C3C2_PLACEMENTS is the review's `c3c2-placements.txt` (lane c3c2's
`group_placement` on the product stack and the 7 dim dense groups).

Says: how many members and witness failures the windows place; the 7 dim
dense groups against c3c2; iterated less block on the same windows, by the
member's offset parity across (lateral colour moves the block estimator at
odd offsets; see `sensor_effects_sweep`).
"""
import json
import re
import statistics as st
import sys

PRODUCT = "1796903300319"
DENSE = ["1796900092655", "1796900324430", "1796900554801", "1796900787786"]
DIM = ["ptp-9792-280", "ptp-9792-281", "ptp-9792-283", "ptp-9792-285", "ptp-9792-295", "ptp-9792-348", "ptp-9792-353"]


def load(d, prefix, s):
    return json.load(open(f"{d}/{prefix}-{s}.json"))["groups"]


def main():
    d, c3path = sys.argv[1], sys.argv[2]
    c3 = {}
    for line in open(c3path):
        p = line.split()
        n = [float(x) for x in re.findall(r"[-+]?\d+\.\d+", line)]
        c3[p[1]] = [(n[i * 4], n[i * 4 + 1], n[i * 4 + 2], n[i * 4 + 3]) for i in range(3)]
    for label, stacks in (("product", [PRODUCT]), ("dense", DENSE)):
        gs = [g for s in stacks for g in load(d, "it", s)]
        mem = [m for g in gs for m in g["windows"]["members"]]
        acc = sum(m["accepted"] for m in mem)
        sig = sorted(max(m["sigma"]) for m in mem if m["sigma"][0] is not None)
        reasons = {}
        for m in mem:
            if not m["accepted"]:
                reasons[m["reason"]] = reasons.get(m["reason"], 0) + 1
        failed = [g for g in gs if g["witness"]["failed"]]
        placed = [g for g in failed if g["windowed_gate"] is not None]
        verdicts = {}
        for g in placed:
            v = g["windowed_gate"]
            k = "pass" if v == "pass" else ("slip (parities)" if "parities" in v else v[:50])
            verdicts[k] = verdicts.get(k, 0) + 1
        print(
            f"{label}: {len(gs)} groups, members accepted {acc} of {len(mem)} (refused: {reasons}); "
            f"larger sigma median {sig[len(sig) // 2]:.4f}, 90th pct {sig[int(0.9 * len(sig))]:.4f}, max {sig[-1]:.4f}"
        )
        print(f"  witness failures {len(failed)}; placed by the windows {len(placed)}; the gate then: {verdicts}")
        if label == "product":
            for g in gs:
                if c3.get(g["group"]) is None:
                    continue
            dx = [
                (m["position"][a] - c3[g["group"]][k][a])
                for g in gs if g["group"] in c3
                for k, m in enumerate(g["windows"]["members"]) for a in (0,)
            ]
            dy = [
                (m["position"][1] - c3[g["group"]][k][1])
                for g in gs if g["group"] in c3
                for k, m in enumerate(g["windows"]["members"])
            ]
            print(
                f"  against lane c3c2 (block estimator, its windows), {len(dx)} members: mean ({st.mean(dx):+.4f}, "
                f"{st.mean(dy):+.4f}), rms ({(sum(x * x for x in dx) / len(dx)) ** .5:.4f}, {(sum(x * x for x in dy) / len(dy)) ** .5:.4f})"
            )
    print()
    print("The 7 dim dense groups the lane left unplaced (review question 3), against lane c3c2:")
    allg = {g["group"]: g for s in DENSE for g in load(d, "it", s)}
    worst = 0.0
    for gid in DIM:
        g = allg[gid]
        print(f"  {gid} plane {g['plane']}: witness: {g['witness']['reason']}; windows then: {g['windowed_gate']}")
        for k, m in enumerate(g["windows"]["members"]):
            c = c3[gid][k]
            dd = (m["position"][0] - c[0], m["position"][1] - c[1])
            worst = max(worst, abs(dd[0]), abs(dd[1]))
            print(
                f"    m{k + 2}: ({m['position'][0]:+.3f}, {m['position'][1]:+.3f}) sigma ({m['sigma'][0]:.4f}, {m['sigma'][1]:.4f}) "
                f"spread ({m['spread'][0]:.3f}, {m['spread'][1]:.3f}) {m['windows_used']} windows, "
                f"{'accepted' if m['accepted'] else 'refused: ' + str(m['reason'])}; c3c2 ({c[0]:+.3f}, {c[1]:+.3f}) "
                f"sd ({c[2]:.3f}, {c[3]:.3f}); less c3c2 ({dd[0]:+.3f}, {dd[1]:+.3f})"
            )
    print(f"  largest difference from c3c2: {worst:.3f}")
    print()
    print("Iterated less block on the same windows, by member (raw difference; the block estimator also over-reads the residual by about 5 %):")
    for s in [PRODUCT, DENSE[0]]:
        a, b = load(d, "it", s), load(d, "bl", s)
        for k in range(3):
            rows = []
            for ga, gb in zip(a, b):
                ma, mb = ga["windows"]["members"][k], gb["windows"]["members"][k]
                if ma["position"][0] is None or mb["position"][0] is None:
                    continue
                rows.append((mb["position"], [ma["position"][i] - mb["position"][i] for i in (0, 1)]))
            odd = st.mode([round(p[0]) % 2 for p, _ in rows])
            print(
                f"  {s} m{k + 2} (offset across {'odd' if odd else 'even'}): n {len(rows)}, mean difference "
                f"({st.mean(r[1][0] for r in rows):+.4f}, {st.mean(r[1][1] for r in rows):+.4f})"
            )


if __name__ == "__main__":
    main()
