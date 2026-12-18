"""Review of qh-ux-02: the end ratio (subject tiles in focus at an end plane over the peak) against
what a cut really leaves out, on the owner's own runs. Read only on D:; all caches in scratch.

python -I endcut.py OUTDIR NAME [NAME ...]

For each run:
  truth  : `strehl subject --json --every 2` on the full run; each subject tile's sharpest sampled plane.
  cuts   : the run as if it had ended at plane c (far cuts) or begun at plane c (near cuts): 13 planes
           spread over the kept part, read by `strehl subject --json`; the end ratio at the cut end and
           the engine's reaches flag.
  loss   : share of the truth's subject tiles whose sharpest plane lies past the cut (strictly past,
           and more than 3 planes past).
Writes OUTDIR/endcut.tsv (one row per reading) and the JSON of every reading.
"""
import json
import os
import pathlib
import subprocess
import sys

CLI = r"C:\strehl-scratch\impl\integration\c19\package\strehl-cli.exe"
S = pathlib.Path(r"C:\strehl-scratch\impl\qh-review-ux")
ROOT = pathlib.Path(r"D:\StrehlCaptures")


def env_for(name):
    env = {k: v for k, v in os.environ.items() if not k.startswith("STREHL_")}
    env["LOCALAPPDATA"] = str(S / "local")
    env["STREHL_CACHE_DIR"] = str(S / "cache")
    env["STREHL_WARPMAP"] = str(S / "warp" / f"{name}.warp")
    env["STREHL_DECODE_THREADS"] = "4"
    return env


def subject(name, out, args):
    if out.exists():
        return json.loads(out.read_text(encoding="utf-8"))
    cmd = [CLI, "subject", "--json", str(ROOT / name), *args]
    p = subprocess.run(cmd, capture_output=True, text=True, env=env_for(name))
    (out.with_suffix(".err")).write_text(p.stderr, encoding="utf-8")
    if p.returncode != 0:
        print("FAILED", name, args, p.returncode, p.stderr[-400:], file=sys.stderr)
        return None
    out.write_text(p.stdout, encoding="utf-8")
    return json.loads(p.stdout)


def spread(lo, hi, n=13):
    if hi - lo + 1 <= n:
        return list(range(lo, hi + 1))
    return sorted({round(lo + i * (hi - lo) / (n - 1)) for i in range(n)})


def profile(j):
    return [t for _, t in j["in_focus"]["per_position"]]


def main():
    outdir = pathlib.Path(sys.argv[1])
    outdir.mkdir(parents=True, exist_ok=True)
    (S / "cache").mkdir(exist_ok=True)
    (S / "local").mkdir(exist_ok=True)
    (S / "warp").mkdir(exist_ok=True)
    rows = ["run\tside\tcut\tkept\tratio\treaches\tloss_past\tloss_past3\tprofile"]
    for name in sys.argv[2:]:
        n = json.loads((ROOT / name / "manifest.json").read_text(encoding="utf-8"))["planned_planes"]
        truth = subject(name, outdir / f"{name}-truth.json", ["--every", "2"])
        if truth is None:
            continue
        planes = truth["provenance"]["planes"]
        focus = [f for f, _ in truth["in_focus"]["per_position"]]
        to_plane = dict(zip(focus, planes))
        m = truth["maps"]
        best = [to_plane.get(f) for f, s in zip(m["focus"], m["subject"]) if s and f is not None]
        total = len(best)
        last = max(planes)
        for side in ("far", "near"):
            for k in (0, 2, 5, 10, 15, 20, 30, 40):
                if k >= n // 2:
                    continue
                if side == "far":
                    c = last - k
                    kept = spread(1, c)
                    past = sum(1 for b in best if b > c) / total
                    past3 = sum(1 for b in best if b > c + 3) / total
                else:
                    c = 1 + k
                    kept = spread(c, last)
                    past = sum(1 for b in best if b < c) / total
                    past3 = sum(1 for b in best if b < c - 3) / total
                j = subject(name, outdir / f"{name}-{side}{c}.json", ["--planes", ",".join(map(str, kept))])
                if j is None:
                    continue
                prof = profile(j)
                peak = max(prof) or 1
                ratio = (prof[-1] if side == "far" else prof[0]) / peak
                reach = j["in_focus"]["reaches_last" if side == "far" else "reaches_first"]
                rows.append(f"{name}\t{side}\t{c}\t{len(kept)}\t{ratio:.3f}\t{reach}\t{past:.4f}\t{past3:.4f}\t"
                            + " ".join(str(round(100 * t / peak)) for t in prof))
                print(rows[-1], flush=True)
    (outdir / "endcut.tsv").write_text("\n".join(rows) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
