"""Review of lane spot-tool: byte comparison of every export format, base build against the lane's build,
on masters and recipes the lane did not use (heals, scale bar, dark key, crop and straighten).

usage: python -I same2.py BASE_EXE MINE_EXE RECIPES_DIR OUT_DIR

Each case runs the `spot-export` example of both builds with `seed` (a recipe without a backdrop gets the
measured ground key, as the desktop seeds it on opening), hashes every file written, then deletes the
exports. Writes OUT_DIR/same2.json and prints one line per file. Masters are read in place, never written.
"""
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

RUNS = Path(r"C:\Users\chris\Pictures\Strehl")
CASES = [
    ("r1-26336", "strehl-1796662060204-26336-0"),
    ("r2-76572-heals-dark", "strehl-1795462016034-76572-0"),
    ("r3-76572-heals-ground", "strehl-1795462016034-76572-0"),
    ("r4-8236-crop-heals", "strehl-1796501579584-8236-0"),
]


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 22), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    base, mine, recipes, out = (Path(a) for a in sys.argv[1:5])
    out.mkdir(parents=True, exist_ok=True)
    table = {}
    all_same = True
    for name, run in CASES:
        master = RUNS / run / "master.tiff"
        for label, exe in (("base", base), ("mine", mine)):
            work = out / f"{name}-{label}"
            started = time.time()
            done = subprocess.run([str(exe), str(master), str(recipes / f"{name}.json"), str(work), "seed"],
                                  capture_output=True, text=True)
            print(name, label, "exit", done.returncode, f"{time.time() - started:.0f} s", flush=True)
            print(done.stdout.strip(), flush=True)
            if done.returncode != 0:
                print(done.stderr)
                raise SystemExit(1)
            table.setdefault(name, {})[label] = {p.name: sha(p) for p in sorted(work.iterdir())}
            for p in sorted(work.iterdir()):
                p.unlink()
            work.rmdir()
        for file, digest in table[name]["base"].items():
            other = table[name]["mine"].get(file)
            same = digest == other
            all_same &= same
            print(f"{name} {file:22s} base {digest[:16]} mine {str(other)[:16]} {'SAME' if same else 'DIFFERENT'}")
        all_same &= table[name]["base"].keys() == table[name]["mine"].keys()
    (out / "same2.json").write_text(json.dumps(table, indent=2), encoding="utf-8")
    print("all same:", all_same)
    raise SystemExit(0 if all_same else 3)


if __name__ == "__main__":
    main()
