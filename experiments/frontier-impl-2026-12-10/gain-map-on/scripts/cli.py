"""Lane gain-map-on: the command line with the switch on by default.

usage: python -I cli.py C16_CLI BRANCH_CLI

The harlequin's master and saved recipe (scratch copies). Every STREHL_* stripped; STREHL_GAIN_MAP set where named.
  identity  HDR AVIF (quality 90, speed 10), SDR AVIF (quality 90, speed 10), TIFF: candidate 16 and this branch, unset
  gate      --gain-map (quality 50, speed 10): candidate 16 unset (refused), this branch unset (written, tmap brand),
            this branch STREHL_GAIN_MAP=off (refused, no file)
Outputs are hashed and deleted.
"""
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lane as L  # noqa: E402

C16, BRANCH = (Path(a).resolve() for a in sys.argv[1:3])
WORK = L.SCRATCH / "work" / "cli"


def develop(exe, out, extra, gain_map=None):
    env = {k: v for k, v in os.environ.items() if not k.startswith("STREHL_")}
    env["LOCALAPPDATA"] = str(WORK / "state")
    if gain_map is not None:
        env["STREHL_GAIN_MAP"] = gain_map
    run = L.run_copy("harlequin")
    done = subprocess.run([str(exe), "develop", "--recipe", str(run / "result.strehl-edits.json"), "--out", str(out),
                           *extra, str(run / "master.tiff")], capture_output=True, text=True, env=env)
    return done.returncode, (done.stdout + done.stderr).strip()[-300:]


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    (WORK / "state").mkdir(exist_ok=True)
    lines = [f"c16 {C16} {L.sha(C16)}", f"branch {BRANCH} {L.sha(BRANCH)}"]
    ok = True
    for name, extra in (("hdr.avif", ["--hdr", "--quality", "90", "--speed", "10"]),
                        ("sdr.avif", ["--quality", "90", "--speed", "10"]), ("out.tiff", [])):
        L.quiet_wait()
        row = {}
        for arm, exe in (("c16", C16), ("branch", BRANCH)):
            out = WORK / f"{arm}-{name}"
            code, _ = develop(exe, out, extra)
            row[arm] = (code, L.sha(out) if out.exists() else None)
            out.unlink(missing_ok=True)
        same = row["c16"][1] is not None and row["c16"][1] == row["branch"][1] and row["c16"][0] == row["branch"][0] == 0
        ok &= same
        lines.append(f"{name}: c16 exit {row['c16'][0]} {row['c16'][1]} | branch exit {row['branch'][0]} "
                     f"{row['branch'][1]} | identical {same}")
    gm = ["--gain-map", "--quality", "50", "--speed", "10"]
    for arm, exe, gain_map, want in (("c16 unset", C16, None, 1), ("branch unset", BRANCH, None, 0),
                                     ("branch off", BRANCH, "off", 1)):
        L.quiet_wait()
        out = WORK / "gm.avif"
        code, said = develop(exe, out, gm, gain_map)
        tmap = out.exists() and b"tmap" in out.read_bytes()[:64]
        written = out.exists()
        out.unlink(missing_ok=True)
        good = code == want and written == (want == 0) and (tmap if want == 0 else True)
        ok &= good
        lines.append(f"--gain-map, {arm}: exit {code} (want {want}); file {written}; tmap brand {tmap}; "
                     f"{'' if want == 0 else said!r}; {'PASS' if good else 'FAIL'}")
    lines.append(f"ALL PASS: {ok}")
    text = "\n".join(lines) + "\n"
    (WORK / "cli.txt").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
