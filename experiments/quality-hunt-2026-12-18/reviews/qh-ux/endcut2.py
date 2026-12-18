"""Review of qh-ux-02, second measure: share of subject tiles whose sharpest plane IS the end plane,
read with every plane near that end (as the render's depth map would give it), against the true loss.

python -I endcut2.py TRUTHDIR OUTDIR NAME [NAME ...]

For each cut the planes read are 9 spread over the kept part plus the 10 planes nearest the cut end,
all consecutive. Writes OUTDIR/endcut2.tsv.
"""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from endcut import ROOT, subject, spread  # noqa: E402


def main():
    truthdir, outdir = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
    outdir.mkdir(parents=True, exist_ok=True)
    rows = ["run\tside\tcut\tratio_dense\tpeak_at_end\tpeak_within2\tloss_past\tloss_past3"]
    for name in sys.argv[3:]:
        truth = json.loads((truthdir / f"{name}-truth.json").read_text(encoding="utf-8"))
        planes = truth["provenance"]["planes"]
        to_plane = dict(zip([f for f, _ in truth["in_focus"]["per_position"]], planes))
        m = truth["maps"]
        best = [to_plane.get(f) for f, s in zip(m["focus"], m["subject"]) if s and f is not None]
        total = len(best)
        last = max(planes)
        n = json.loads((ROOT / name / "manifest.json").read_text(encoding="utf-8"))["planned_planes"]
        for side in ("far", "near"):
            for k in (0, 2, 5, 10, 15, 20, 30, 40):
                if k >= n // 2:
                    continue
                if side == "far":
                    c = last - k
                    kept = sorted(set(spread(1, c, 9)) | set(range(max(1, c - 9), c + 1)))
                    past = sum(1 for b in best if b > c) / total
                    past3 = sum(1 for b in best if b > c + 3) / total
                else:
                    c = 1 + k
                    kept = sorted(set(spread(c, last, 9)) | set(range(c, min(last, c + 9) + 1)))
                    past = sum(1 for b in best if b < c) / total
                    past3 = sum(1 for b in best if b < c - 3) / total
                j = subject(name, outdir / f"{name}-{side}{c}.json", ["--planes", ",".join(map(str, kept))])
                if j is None:
                    continue
                per = j["in_focus"]["per_position"]
                prof = [t for _, t in per]
                peak = max(prof) or 1
                end_focus = per[-1][0] if side == "far" else per[0][0]
                ratio = (prof[-1] if side == "far" else prof[0]) / peak
                fp = [f for _, f in per]
                order = fp if side == "far" else fp[::-1]
                near_end = set(order[-3:])  # the end plane and the two before it
                jm = j["maps"]
                sub = [f for f, s in zip(jm["focus"], jm["subject"]) if s and f is not None]
                at_end = sum(1 for f in sub if f == end_focus) / max(len(sub), 1)
                within2 = sum(1 for f in sub if f in near_end) / max(len(sub), 1)
                rows.append(f"{name}\t{side}\t{c}\t{ratio:.3f}\t{at_end:.4f}\t{within2:.4f}\t{past:.4f}\t{past3:.4f}")
                print(rows[-1], flush=True)
    (outdir / "endcut2.tsv").write_text("\n".join(rows) + "\n", encoding="utf-8")


main()
