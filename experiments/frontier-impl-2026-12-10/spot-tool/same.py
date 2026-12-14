"""Byte comparison of every export format between two builds of spot-export (lane spot-tool).

usage: python -I same.py BASE_EXE MINE_EXE OUT_DIR KEEP_DIR

For each master (runs/a, runs/b, runs/c) and each build: run the example on the master and its sidecar with
`seed`, hash every file it wrote, then delete the exports (master a's exports from MINE are moved to
KEEP_DIR for later crops). Prints one line per file and writes OUT_DIR/same.json.
"""
import hashlib
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

RUNS = Path(r"C:\strehl-scratch\impl\spot-tool\runs")


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 22), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    base, mine, out, keep = (Path(a) for a in sys.argv[1:5])
    out.mkdir(parents=True, exist_ok=True)
    keep.mkdir(parents=True, exist_ok=True)
    table = {}
    for name in ("a", "b", "c"):
        run = RUNS / name
        for label, exe in (("base", base), ("mine", mine)):
            work = out / f"{name}-{label}"
            started = time.time()
            done = subprocess.run([str(exe), str(run / "master.tiff"), str(run / "result.strehl-edits.json"),
                                   str(work), "seed"], capture_output=True, text=True)
            print(name, label, "exit", done.returncode, f"{time.time() - started:.0f} s")
            print(done.stdout.strip())
            if done.returncode != 0:
                print(done.stderr)
                raise SystemExit(1)
            hashes = {p.name: sha(p) for p in sorted(work.iterdir())}
            table.setdefault(name, {})[label] = hashes
            for p in sorted(work.iterdir()):
                if name == "a" and label == "mine":
                    shutil.move(str(p), str(keep / p.name))
                else:
                    p.unlink()
            work.rmdir()
        same = table[name]["base"] == table[name]["mine"]
        for file, digest in table[name]["base"].items():
            other = table[name]["mine"].get(file)
            print(f"{name} {file:22s} base {digest[:16]} mine {str(other)[:16]} "
                  f"{'SAME' if digest == other else 'DIFFERENT'}")
        print(name, "all same:", same)
    (out / "same.json").write_text(json.dumps(table, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
