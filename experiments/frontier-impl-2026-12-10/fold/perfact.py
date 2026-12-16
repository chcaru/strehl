"""Run fold_check once per new fact, with only the sources that fact cites.

    git show c54f5895f:docs/research/SYNTHESIS.md > <scratch>/SYNTHESIS-main.md
    python -I perfact.py <worktree> <scratch>
Writes one temporary fold file and one output file per fact under <scratch> (outside the repository)
and prints, per fact, the checker's exit code and any unmatched or small-integer tokens. The
SYNTHESIS source is the copy from main, never the folded file, so that the new rows cannot be their
own source.
"""
import ast
import io
import os
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8")
WT = sys.argv[1]
HERE = sys.argv[2]
E = os.path.join(WT, "experiments", "frontier-impl-2026-12-10")
FOLD = os.path.join(E, "fold-synthesis.py")
CHECK = os.path.join(WT, "experiments", "ORCH-drift-check", "fold_check.py")
SYN = os.path.join(HERE, "SYNTHESIS-main.md")
assert os.path.exists(SYN), "make the copy of main's SYNTHESIS first"

CITED = {
    1996: ["gate-windows.md", "reviews/gate-windows.md", "reviews/p4a.md", "README.md"],
    1997: ["restore-gear.md", "reviews/restore-gear.md", "README.md"],
    1998: ["restore-plan.md", "reviews/restore-plan.md"],
    1999: ["restore-short.md", "reviews/restore-short.md", "reviews/restore-short-2.md"],
    2000: ["p4b.md", "reviews/p4b.md", "reviews/screen-rest.md"],
    2001: ["reviews/rework-c6-c1.md", "expose-long.md", "reviews/expose-long.md"],
    2002: ["matched-fusion.md", "reviews/matched-fusion.md"],
    2003: ["rig-night4.md", "reviews/frame-blur.md", "night6-analysis.md", "reviews/night6-analysis.md"],
    2004: ["night6-analysis.md", "reviews/night6-analysis.md"],
    2005: ["frame-blur.md", "reviews/frame-blur.md", "README.md"],
    2006: ["finish-export.md", "reviews/finish-export.md"],
    2007: ["f4-proto.md", "p2-hits.md", "f3-focus.md"],
    2008: ["restore-gear.md"],
    2009: ["relief.md", "reviews/relief.md", "README.md", "reviews/screen-rest.md"],
    2010: ["d6-gainmap.md", "reviews/d6-gainmap.md", "reviews/screen-rest.md", "d6-gainmap-timing.md"],
    2011: ["step-thin.md", "reviews/step-thin.md", "reviews/restore-short-2.md"],
}

src = io.open(FOLD, encoding="utf-8").read()
tree = ast.parse(src)
facts = None
for node in ast.walk(tree):
    if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "NEW_FACTS" for t in node.targets):
        facts = ast.literal_eval(node.value)
assert facts

worst = 0
for n, fact, cons in facts:
    tmp = os.path.join(HERE, "pf-%d.py" % n)
    with io.open(tmp, "w", encoding="utf-8") as fh:
        fh.write("NEW_FACTS = [(%d, %r, %r)]\n" % (n, fact, cons))
    srcs = [os.path.join(E, *p.split("/")) for p in CITED[n]] + [SYN]
    r = subprocess.run([sys.executable, "-I", CHECK, tmp] + srcs, capture_output=True, text=True,
                       encoding="utf-8")
    out = r.stdout
    lines = out.splitlines()
    flag = []
    take = False
    for l in lines:
        if l.startswith("SMALL INTEGERS") or l.startswith("*** UNMATCHED"):
            take = True
            flag.append(l)
            continue
        if take and (l.startswith("QUALIFIERS") or l.startswith("RED") or l.startswith("GREEN")):
            take = False
        if take and l.strip():
            flag.append(l)
    print("fact %d: exit %d  %s" % (n, r.returncode, " | ".join(flag) if flag else "all numbers found"))
    worst = max(worst, r.returncode)
    with io.open(os.path.join(HERE, "pf-%d.txt" % n), "w", encoding="utf-8") as fh:
        fh.write(out + r.stderr)
print("worst exit", worst)
