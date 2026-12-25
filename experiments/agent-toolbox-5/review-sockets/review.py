"""review.py <job> : the folds of this review, on kept windows, under the PC's shared lock.

  bad      bad patches against a window without its planes: refused before the card, or let through? (no lock)
  pairs    my three patches against the same change built from source, two windows
  nothing  the program before the sockets against the one with them, card and processor, two windows
  cache    rule 52: one cache folder, patches coming and going, against a new folder for each
  knock    every kernel of the fold taken out by a patch, one at a time: which of them does a window run at all?
  quick    the quick build against the release build, card and processor, two windows
  selftest what the card's own test says of a patch (claim 5)
  silent   patches that are named and do nothing
  safety   route B's three refusals, repeated
  mistakes bad patches that got past `bad`, folded

STREHL_REVIEW is the work folder, STREHL_WINDOWS the store of kept windows, STREHL_LOCKS the locks. One line a
fold goes to numbers/<job>.jsonl. Every float is compared by the hash of the whole file.
"""
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import time

import numpy as np
import psutil

LANE = "tb5-review-sockets"
G, WINDOWS, LOCKS = (pathlib.Path(os.environ[n]) for n in ("STREHL_REVIEW", "STREHL_WINDOWS", "STREHL_LOCKS"))
LANE_BIN = G.parent / "tb5-sockets" / "bin"  # the study's own programs, read only
LOCK, QUEUE, QUIET = LOCKS / "gpu.lock", LOCKS / "queue", LOCKS / "quiet.flag"
HERE = pathlib.Path(__file__).parent
PATCHES = HERE / "patches"
SHADER = HERE.parents[2] / "crates/strehl-gpu/src/fold.wgsl"


def free():
    return psutil.virtual_memory().available / 2**30


class Turn:
    """One ticket, then the lock; both are given back whatever happens."""

    def __enter__(self):
        self.ticket = QUEUE / f"{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}-{LANE}-{os.getpid()}.txt"
        self.ticket.write_text(f"{LANE}\n")
        try:
            while True:
                names = sorted(t.name for t in QUEUE.iterdir())
                ready = names and names[0] == self.ticket.name and not LOCK.exists() and not QUIET.exists()
                if ready and free() >= 27:
                    mine = LOCKS / f".{LANE}-{os.getpid()}"
                    mine.mkdir(exist_ok=True)
                    (mine / "owner.txt").write_text(f"{LANE} pid {os.getpid()} {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
                    try:
                        mine.rename(LOCK)
                        self.started = time.time()
                        return self
                    except OSError:
                        shutil.rmtree(mine, ignore_errors=True)
                time.sleep(1)
        except BaseException:
            self.ticket.unlink(missing_ok=True)
            raise

    def __exit__(self, *_):
        owner = LOCK / "owner.txt"
        if owner.exists() and f"pid {os.getpid()} " in owner.read_text():
            owner.unlink()
            LOCK.rmdir()
        self.ticket.unlink(missing_ok=True)

    def check(self):
        assert time.time() - self.started < 840, "fifteen minutes a job"
        assert free() > 10, "memory"


def fold(program, window, out, *options, cache="cache"):
    """One fold; what came out, by the hash of its bytes."""
    shutil.rmtree(out, ignore_errors=True)
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(("STREHL_", "RAYON_"))}
    env |= {"LOCALAPPDATA": str(G / "local"), "TEMP": str(G / "temp"), "TMP": str(G / "temp"),
            "STREHL_CACHE_DIR": str(G / cache)}
    # The three that this PC's rules ask for: a window's fold drops them and says so.
    env |= {"STREHL_DECODE_THREADS": "4", "STREHL_READ_AHEAD_MB": "2048", "STREHL_PYRAMID_WORKERS": "2"}
    build = json.loads((window / "window.json").read_text())["build"][:12]
    cmd = [str(program), "window", str(window), "--out", str(out), "--filled-by", build, "--as-filled", *options]
    try:
        p = subprocess.run(cmd, env=env, capture_output=True, text=True, encoding="utf8", errors="replace", timeout=int(os.environ.get("REVIEW_LIMIT", 300)))
        code, said = p.returncode, p.stderr
    except subprocess.TimeoutExpired as late:  # our own child; run() has ended it
        code, said = "timeout", str(late.stderr)
    row = {"exit": code, "written": sorted(f.name for f in out.glob("*")) if out.exists() else []}
    lights = {f.name: hashlib.sha256(f.read_bytes()).hexdigest()[:12] for f in sorted(out.glob("*.f32"))}
    row["files"] = lights
    if code != 0:
        row["said"] = said.strip()[-700:]
    else:
        row["banner"] = [l.strip() for l in said.splitlines() if "gpu fold" in l or "patch" in l.lower()]
        row["patches"] = json.loads((out / "fold.json").read_text()).get("patches")
    row["written"] = len(row["written"])
    return row


def note(job, **row):
    row = {"at": time.strftime("%Y-%m-%d %H:%M:%S")} | row
    (HERE / "numbers").mkdir(exist_ok=True)
    with open(HERE / "numbers" / f"{job}.jsonl", "a", newline="\n") as f:
        f.write(json.dumps(row) + "\n")
    short = {k: v for k, v in row.items() if k not in ("at", "files", "patches", "banner")}
    print(json.dumps(short)[:600], flush=True)


def light(row, on="card"):
    return row["files"].get(f"light-{on}.f32")


def values(folder, on="card"):
    return np.fromfile(folder / f"light-{on}.f32", dtype=np.float32)


def differ(a, b, on="card"):
    """Share of the values that differ, and the greatest difference in DN."""
    a, b = values(a, on), values(b, on)
    odd = a.view(np.uint32) != b.view(np.uint32)
    return {"share": round(float(odd.mean()), 6), "most_dn": round(float(np.nanmax(np.abs(a - b))), 3)}


def two():
    return WINDOWS / "beetle", WINDOWS / "scarab"


ENGINE = G / "bin" / "release-none.exe"


HAZE = ["--set", "STREHL_PYRAMID_COARSE_EVIDENCE=relative-contrast"]


def job_pairs():
    with Turn() as turn:
        for window in two():
            for rule, options in (("as it is", []), ("haze rule on", HAZE)):
                own = G / "out" / "own"
                base = fold(ENGINE, window, own, *options)
                note("pairs", window=window.name, rule=rule, what="unpatched", exit=base["exit"], files=base["files"])
                for name in ("slack", "tame", "burt"):
                    turn.check()
                    a = fold(ENGINE, window, G / "out" / "a", *options, "--patch", str(PATCHES / f"{name}.wgsl"))
                    b = fold(G / "bin" / f"release-{name}.exe", window, G / "out" / "b", *options)
                    note("pairs", window=window.name, rule=rule, what=name, exits=[a["exit"], b["exit"]],
                         same=bool(a["files"]) and a["files"] == b["files"], patch=light(a), built=light(b), of=len(a["files"]),
                         against_unpatched=differ(G / "out" / "a", own), banner=a["banner"], patches=a["patches"])


def job_nothing():
    with Turn() as turn:
        for window in two():
            for on in ("card", "processor"):
                turn.check()
                before = fold(LANE_BIN / "strehl-base.exe", window, G / "out" / "a", "--on", on)
                after = fold(ENGINE, window, G / "out" / "b", "--on", on)
                note("nothing", window=window.name, on=on, exits=[before["exit"], after["exit"]],
                     same=bool(before["files"]) and before["files"] == after["files"], light=light(after, on))


def job_cache():
    """One name, `today.wgsl`, its text swapped under it: yesterday's patch and today's name."""
    window, one = WINDOWS / "beetle", G / "temp" / "today.wgsl"
    shutil.rmtree(G / "cache-one", ignore_errors=True)
    kept = lambda c: sorted(f"{f.name} {hashlib.sha256(f.read_bytes()).hexdigest()[:12]}" for f in (G / c).rglob("*") if f.is_file())
    with Turn() as turn:
        for step, name in enumerate(("none", "tame", "none", "burt", "tame", "slack", "none")):
            turn.check()
            options = []
            if name != "none":
                shutil.copy(PATCHES / f"{name}.wgsl", one)
                options = ["--patch", str(one)]
            shared = fold(ENGINE, window, G / "out" / "a", *options, cache="cache-one")
            fresh_dir = f"cache-new-{step}"
            shutil.rmtree(G / fresh_dir, ignore_errors=True)
            fresh = fold(ENGINE, window, G / "out" / "b", *options, cache=fresh_dir)
            note("cache", step=step, patch=name, same=bool(shared["files"]) and shared["files"] == fresh["files"], light=light(shared),
                 kept_shared=kept("cache-one"), kept_new=kept(fresh_dir), patches=shared["patches"])
            shutil.rmtree(G / fresh_dir, ignore_errors=True)


def functions():
    """Every entry point of the shader with its whole text, read with a pattern and not with the prototype's reader."""
    text = SHADER.read_text().replace("\r\n", "\n")
    whole = re.finditer(r"@compute @workgroup_size\(256\)\nfn (\w+)\((?:.|\n)*?\n\}\n", text)
    return {m[1]: m[0] for m in whole}


def job_knock():
    window = WINDOWS / "beetle"
    todo = [(h, n, t) for h in (False, True) for n, t in functions().items()]
    done = set()
    log = HERE / "numbers" / "knock.jsonl"
    if log.exists():
        done = {(r["haze"], r["kernel"]) for r in map(json.loads, log.read_text().splitlines())}
    own = {}
    with Turn() as turn:
        for h, name, text in todo:
            if (h, name) in done:
                continue
            if time.time() - turn.started > 780:
                print("the job's time is up: start it again for the rest")
                return
            turn.check()
            options = HAZE if h else []
            if h not in own:
                own[h] = light(fold(ENGINE, window, G / "out" / "own", *options))
            at = text.index("{\n") + 2
            patch = G / "temp" / f"knock-{name}.wgsl"
            patch.write_text(text[:at] + "    if (p.a.x != 4294967295u) { return; }\n" + text[at:])
            r = fold(ENGINE, window, G / "out" / "a", *options, "--patch", str(patch))
            note("knock", haze=h, kernel=name, exit=r["exit"], acts=light(r) != own[h],
                 record=[q["replaces"] for q in r.get("patches") or []], said=r.get("said"))


def job_quick():
    with Turn() as turn:
        for window in two():
            for what in ("none", "sharp-both", "burt"):
                for on in ("card", "processor"):
                    if (what, on) == ("burt", "processor") or (what, on) == ("sharp-both", "card"):
                        continue  # that change does not touch that fold
                    turn.check()
                    a = fold(G / "bin" / f"release-{what}.exe", window, G / "out" / "a", "--on", on)
                    b = fold(G / "bin" / f"quick-{what}.exe", window, G / "out" / "b", "--on", on)
                    note("quick", window=window.name, what=what, on=on, exits=[a["exit"], b["exit"]],
                         same=bool(a["files"]) and a["files"] == b["files"], light=light(a, on), of=len(a["files"]))


def job_silent():
    """A patch is named, the fold ends well, and is the picture the unpatched one?"""
    window = WINDOWS / "beetle"
    votes, proc = str(PATCHES / "no-votes.wat"), ["--on", "processor"]
    with Turn() as turn:
        for what, options, patch in (
            ("a module's vote, as the engine is", proc, votes),
            ("a module's vote, --without pooled", [*proc, "--without", "pooled"], votes),
            ("the placing's kernel, in a window", [], str(HERE / "bad" / "patch-for-gather.wgsl")),
            ("the haze rule's gain, haze off", [], str(HERE / "bad" / "never-run.wgsl")),
            ("the haze rule's gain, haze on", HAZE, str(HERE / "bad" / "never-run.wgsl")),
            ("the last clamp's slack, --without clamp", ["--without", "clamp"], str(PATCHES / "slack.wgsl")),
        ):
            turn.check()
            own = fold(ENGINE, window, G / "out" / "own", *options)
            r = fold(ENGINE, window, G / "out" / "a", *options, "--patch", patch)
            note("silent", what=what, exits=[own["exit"], r["exit"]], patch_acts=own["files"] != r["files"],
                 record=[[q["file"], q["replaces"]] for q in r.get("patches") or []], said=r.get("said"), banner=r.get("banner"))


def job_selftest():
    """Claim 5: what the card's own test, which `auto` asks before a whole render, says of each patch."""
    names = ["none", "slack", "tame", "burt"]
    files = [PATCHES / f"{n}.wgsl" for n in names[1:]] + [HERE / "bad" / n for n in ("patch-for-gather.wgsl", "never-run.wgsl")]
    with Turn() as turn:
        for f in ["none", *files]:
            turn.check()
            kept = G / "temp" / "verdicts"
            if f == "none":
                shutil.rmtree(kept, ignore_errors=True)
            env = os.environ | {"REVIEW_PATCH": str(f), "REVIEW_KEEP": str(kept)}
            p = subprocess.run([str(G / "bin" / "selftest.exe"), "--ignored", "--nocapture"], env=env, capture_output=True,
                               text=True, encoding="utf8", errors="replace", timeout=300)
            said = [l[:230] for l in p.stdout.splitlines() if l.startswith(("REPLACES", "FOLD", "HAZE", "KEPT"))]
            note("selftest", patch=getattr(f, "name", f), exit=p.returncode, says=said)


def stub():
    """A kept window without its planes: the patch is read and compiled, and nothing can be folded."""
    to = G / "stub"
    to.mkdir(exist_ok=True)
    if not (to / "window.json").exists():
        shutil.copy(WINDOWS / "beetle" / "window.json", to)
    return to


def job_bad():
    window = stub()
    for f in sorted((HERE / "bad").glob("*")):
        on = ["--on", "processor"] if f.suffix in (".wat", ".dll") else []
        r = fold(ENGINE, window, G / "out" / "bad", *on, "--patch", str(f))
        past = "cannot find the file" in r["said"]  # planes.bin, which the stub lacks
        note("bad", patch=f.name, exit=r["exit"], let_through=past, said=None if past else r["said"][-420:])


def job_mistakes():
    window = WINDOWS / "beetle"
    with Turn() as turn:
        own = fold(ENGINE, window, G / "out" / "own")
        for name in sys.argv[2:]:
            turn.check()
            r = fold(ENGINE, window, G / "out" / "a", "--patch", str(HERE / "bad" / name))
            extra = differ(G / "out" / "a", G / "out" / "own") if r["files"] else {}
            note("mistakes", patch=name, exit=r["exit"], written=r["written"], as_unpatched=light(r) == light(own) if r["files"] else None,
                 banner=r.get("banner"), patches=r.get("patches"), said=r.get("said"), **extra)


def job_safety():
    theirs = HERE.parent / "sockets" / "patches"
    with Turn() as turn:
        for name in ("reach-out.wat", "outside.wat", "endless.wat"):
            turn.check()
            r = fold(ENGINE, WINDOWS / "beetle", G / "out" / "a", "--on", "processor", "--patch", str(theirs / name))
            note("safety", patch=name, exit=r["exit"], pictures=len(r["files"]), said=r.get("said", "")[-330:])


if __name__ == "__main__":
    globals()[f"job_{sys.argv[1]}"]()
