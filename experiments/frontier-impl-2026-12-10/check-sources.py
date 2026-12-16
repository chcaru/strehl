"""Check the source column of the fold (fold-synthesis.py, SOURCES): every cited revision is a commit
on main's first-parent line up to BASE, the main commit the fold read (c54f5895f), and every cited file
is the same at that commit as at BASE. So the row cites the revision that was read. (Until the review
round this compared with HEAD; a later correction on main to a cited file, such as the README's, must
not move the citation of what was read, so the comparison is with BASE.)

    python -I check-sources.py           # exit 0 when every citation holds, 1 otherwise
"""
import ast
import io
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PREFIX = "experiments/frontier-impl-2026-12-10/"
BASE = "c54f5895f"


def git(*args):
    return subprocess.run(["git", "-C", str(ROOT)] + list(args), capture_output=True, text=True)


def sources():
    tree = ast.parse(io.open(HERE / "fold-synthesis.py", encoding="utf-8").read())
    env = {"E": "frontier-impl-2026-12-10"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "SOURCES" for t in node.targets):
            return eval(compile(ast.Expression(node.value), "SOURCES", "eval"), {}, env)
    raise SystemExit("no SOURCES")


def main():
    first_parent = set(git("rev-list", "--first-parent", "--abbrev-commit", "--abbrev=9",
                           BASE).stdout.split())
    bad = 0
    checked = 0
    for n, text in sorted(sources().items()):
        # Each citation group: one or more `file` names, then "@ <sha>".
        # The files of a citation are those named between the previous "@ <sha>" and this one.
        start = 0
        for m in re.finditer(r"@ ([0-9a-f]{9})", text):
            group, sha = text[start:m.start()], m.group(1)
            start = m.end()
            files = re.findall(r"`([^`]+\.md)`", group)
            if sha not in first_parent:
                print("fact %d: %s is not on main's first-parent line up to the base" % (n, sha))
                bad += 1
            for f in files:
                path = PREFIX + f
                r = git("diff", "--quiet", sha, BASE, "--", path)
                exists = git("cat-file", "-e", "%s:%s" % (sha, path)).returncode == 0
                ok = r.returncode == 0 and exists
                checked += 1
                if not ok:
                    bad += 1
                print("fact %d: %-34s @ %s  %s" % (n, f, sha, "same as at the base" if ok else "*** DIFFERS OR ABSENT"))
    print("%d citations checked, %d failing" % (checked, bad))
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
