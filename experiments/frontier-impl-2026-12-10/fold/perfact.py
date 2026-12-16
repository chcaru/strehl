"""Run fold_check once per new fact, with only the sources that fact cites.

    & experiments\\frontier-impl-2026-12-10\\fold\\run-fold-check.ps1 <scratch> <out>   (writes <scratch>\\src)
    python -I perfact.py <worktree> <scratch>

The files a fact cites are read from its source column (SOURCES in fold-synthesis.py), and each is taken
as it stood at main c54f5895f from <scratch>\\src (written by run-fold-check.ps1), with SYNTHESIS as it
stood there too, so that neither the new rows nor a record corrected afterwards counts as a source.
Writes one temporary fold file and one output per fact under <scratch>; prints, per fact, the checker's
exit code and any unmatched or small-integer tokens; exits with the worst code.
"""
import ast
import io
import os
import re
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8")
WT = sys.argv[1]
HERE = sys.argv[2]
E = os.path.join(WT, "experiments", "frontier-impl-2026-12-10")
FOLD = os.path.join(E, "fold-synthesis.py")
CHECK = os.path.join(WT, "experiments", "ORCH-drift-check", "fold_check.py")
SRC = os.path.join(HERE, "src")
SYN = os.path.join(SRC, "SYNTHESIS.md")
assert os.path.exists(SYN), "run run-fold-check.ps1 first: it writes the sources at the base"

tree = ast.parse(io.open(FOLD, encoding="utf-8").read())
facts = sources = None
for node in ast.walk(tree):
    if isinstance(node, ast.Assign):
        name = getattr(node.targets[0], "id", "")
        if name == "NEW_FACTS":
            facts = ast.literal_eval(node.value)
        if name == "SOURCES":
            sources = eval(compile(ast.Expression(node.value), "S", "eval"), {},
                           {"E": "frontier-impl-2026-12-10"})
assert facts and sources

worst = 0
for n, fact, cons in facts:
    cited = sorted(set(re.findall(r"`([^`]+\.md)`", sources[n])))
    srcs = []
    for c in cited:
        p = os.path.join(SRC, c.replace("/", "__"))
        assert os.path.exists(p), "fact %d cites %s, not among the exported sources" % (n, c)
        srcs.append(p)
    tmp = os.path.join(HERE, "pf-%d.py" % n)
    with io.open(tmp, "w", encoding="utf-8") as fh:
        fh.write("NEW_FACTS = [(%d, %r, %r)]\n" % (n, fact, cons))
    r = subprocess.run([sys.executable, "-I", CHECK, tmp] + srcs + [SYN], capture_output=True,
                       text=True, encoding="utf-8")
    flag, take = [], False
    for l in r.stdout.splitlines():
        if l.startswith("SMALL INTEGERS") or l.startswith("*** UNMATCHED"):
            take = True
            flag.append(l)
            continue
        if take and (l.startswith("QUALIFIERS") or l.startswith("RED") or l.startswith("GREEN")):
            take = False
        if take and l.strip():
            flag.append(l)
    print("fact %d: exit %d  (%d cited files)  %s" % (n, r.returncode, len(srcs),
                                                    " | ".join(flag) if flag else "all numbers found"))
    worst = max(worst, r.returncode)
    with io.open(os.path.join(HERE, "pf-%d.txt" % n), "w", encoding="utf-8") as fh:
        fh.write(r.stdout + r.stderr)
print("worst exit", worst)
raise SystemExit(worst)
