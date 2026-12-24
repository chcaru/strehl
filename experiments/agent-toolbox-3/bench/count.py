"""What the lanes of one round built before they could ask their question.

python -B count.py <round folder> > tables/count.txt

Reads the scripts and patches of every lane under the round folder (and of its `reviews`), sorts each by
its name and by the words of its own first lines, and counts lanes by kind. A script may be of more than
one kind. It opens no picture, no capture and no program. The words are in KINDS: change them and the
count changes, so the tables carry the names of the files counted.
`--files <kind>` prints the files of a kind, for checking by eye.
"""
import ast
import difflib
import re
import sys
from pathlib import Path

SUFFIXES = {".py", ".sh", ".ps1", ".rs", ".patch", ".diff", ".wgsl"}

# kind: (pattern over the first lines, pattern over the file name)
KINDS = {
    "driver": (r"render lock|shared lock|render's? rule|render rule|under the lock|isolated strehl|"
               r"one render at a time|runner|lock of heavy work|renders? (and|of) .{0,40}lock|"
               r"render arms|one heavy job|isolated", r"^(run\d*|render|lane|locked|guard|lockrun)$"),
    "crops": (r"native crops?|side by side|contact sheet|crops of|native pairs|display transform|"
              r"owner's pairs|montage|under each other", r"crop|pairs?\d*$|sheet|panel|xpair"),
    "raws": (r"\braws?\b|raw frames?|single planes?|single frames?|captured planes?|every shot|"
             r"LibRaw|each plane|sharpest .{0,20}plane|sharp planes?|shots of", r"raw|singles?$|planes$"),
    "inside": (r"replay of|replay |pyramid fold|the fold (on|in|takes)|region dump|finish dump|"
               r"per-frame dump|finish dumps|weight dump|Python fold|diagnostic seam|"
               r"level by level|folded by", r"dump|replay|fold"),
    "differ": (r"differ|SHA-256|hash|bit for bit|same picture|what an arm changes|what changed|"
               r"against today|against the default|audit", r"^cmp|compare|diff|same|identity|audit"),
    "made": (r"plant|made (stack|data|arrays|places)|known (answer|truth)|controls\b|must fail|"
             r"synthetic|golden|commission", r"plant|made|truth|control|mustfail|golden|selfcheck"),
    "mutate": (r"mutat|broken versions|breakages|break the code|wrong versions|wrong fix|breaks, one",
               r"mutate|mutant|gap"),
}
COPIED = re.compile(r"cop(y|ied) (of|from)|adapted from|taken from|paths changed|made general", re.I)
DUMP = re.compile(r"STREHL_[A-Z0-9_]*DUMP")


def words(path, text):
    """The file's own first words: its docstring, or its first five comment lines."""
    if path.suffix == ".py":
        try:
            said = ast.get_docstring(ast.parse(text))
            if said:
                return re.sub(r"\s+", " ", said)[:700]
        except SyntaxError:
            pass
    return " ".join(re.findall(r"^(?:#|//!?|\+//!?)\s*(.+)$", text, re.M)[:5])[:700]


def lanes(root):
    for folder in sorted(p for p in root.iterdir() if p.is_dir()):
        if folder.name == "reviews":
            for sub in sorted(p for p in folder.iterdir() if p.is_dir()):
                yield "review of " + sub.name, sub
        elif folder.name.startswith("qf-"):
            yield folder.name, folder


def read(root):
    found = {}
    for lane, folder in lanes(root):
        files = []
        for path in sorted(folder.rglob("*")):
            if path.suffix not in SUFFIXES or not path.is_file():
                continue
            text = path.read_text("utf-8", "replace")
            said = words(path, text)
            kinds = {k for k, (w, n) in KINDS.items()
                     if re.search(w, said, re.I) or re.search(n, path.stem, re.I)}
            files.append((path.relative_to(folder).as_posix(), text, said, kinds))
        if files:
            found[lane] = files
    return found


def copies(found):
    """Files of one name in several lanes: how much of each is the same as an earlier one."""
    seen, rows = {}, []
    for lane, files in found.items():
        for name, text, _, _ in files:
            if not name.endswith(".py") or text.count("\n") < 30:
                continue
            lines = [x.strip() for x in text.splitlines() if x.strip()]
            stem = Path(name).stem.rstrip("0123456789")
            best = (0.0, None)
            for other, before in seen.get(stem, []):
                share = difflib.SequenceMatcher(None, before, lines, autojunk=False).ratio()
                best = max(best, (share, other), key=lambda b: b[0])
            seen.setdefault(stem, []).append((lane, lines))
            if best[0] >= 0.6:
                rows.append((stem, lane, best[1], best[0], len(lines)))
    return rows


def main():
    root = Path(sys.argv[1])
    found = read(root)
    if "--files" in sys.argv:
        kind = sys.argv[sys.argv.index("--files") + 1]
        for lane, files in found.items():
            for name, text, said, kinds in files:
                if kind in kinds:
                    print(f"{lane}/{name} [{text.count(chr(10))}] {said[:110]}")
        return
    total = sum(len(f) for f in found.values())
    lines = sum(t.count("\n") for f in found.values() for _, t, _, _ in f)
    author = [k for k in found if not k.startswith("review")]
    print(f"{len(found)} folders with scripts: {len(author)} lanes, {len(found) - len(author)} reviews; "
          f"{total} files, {lines} lines\n")
    some = [t for f in found.values() for _, t, _, s in f if s]
    print(f"{len(some)} files, {sum(t.count(chr(10)) for t in some)} lines, are of at least one kind below\n")
    print("kind     lanes  reviews  files  lines")
    for kind in KINDS:
        inside = {k: [t for _, t, _, s in f if kind in s] for k, f in found.items()}
        inside = {k: v for k, v in inside.items() if v}
        mine = [k for k in inside if not k.startswith("review")]
        print(f"{kind:8} {len(mine):5} {len(inside) - len(mine):8} {sum(map(len, inside.values())):6} "
              f"{sum(t.count(chr(10)) for v in inside.values() for t in v):6}")
    print("\nlane by lane: files of each kind (a file may count twice)")
    print(f"{'':28}" + "".join(f"{k:>8}" for k in KINDS) + "   files  lines")
    for lane, files in found.items():
        print(f"{lane:28}" + "".join(f"{sum(k in s for *_, s in files) or '.':>8}" for k in KINDS)
              + f"{len(files):8}{sum(t.count(chr(10)) for _, t, _, _ in files):7}")
    said = [(k, n) for k, f in found.items() for n, _, w, _ in f if COPIED.search(w)]
    print(f"\n{len(said)} files say in their own first lines that they are copied or adapted")
    rows = copies(found)
    print(f"{len(rows)} files of 30 lines or more share six lines in ten or more with an older file of the same "
          f"name: {sum(r[4] for r in rows)} lines")
    for stem in sorted({r[0] for r in rows}, key=lambda s: -sum(r[4] for r in rows if r[0] == s))[:12]:
        of = [r for r in rows if r[0] == stem]
        print(f"  {stem:12} {len(of):3} copies {sum(r[4] for r in of):6} lines")
    dumps = {}
    for lane, files in found.items():
        for name, text, _, _ in files:
            if name.endswith((".patch", ".diff", ".rs")):
                for switch in DUMP.findall("\n".join(x for x in text.splitlines() if not x.startswith("-"))):
                    dumps.setdefault(switch, set()).add(lane)
    print("\nswitches that write the fold's inside out, in a lane's own patch or Rust file:")
    for switch, where in sorted(dumps.items()):
        print(f"  {switch}: {', '.join(sorted(where))}")


main()
