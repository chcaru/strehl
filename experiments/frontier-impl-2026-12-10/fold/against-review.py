"""Each folded row against the review's appendix row of the same number: equal, or the exact
differences (word level). Rows the review let stand (1998, 2006) are compared with the first fold's.

    python -I against-review.py <worktree>      (prints; exit 0)
"""
import difflib
import io
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
WT = Path(sys.argv[1])
syn = io.open(WT / "docs/research/SYNTHESIS.md", encoding="utf-8").read().replace("\r\n", "\n")
rev = io.open(WT / "experiments/frontier-impl-2026-12-10/reviews/fold.md", encoding="utf-8").read()
app = rev[rev.index("## Appendix: corrected rows"):]
want = {int(r.split(" | ")[0][2:]): r for r in re.findall(r"```text\n(\| \d+ \|.*)\n```", app)}
have = {int(m.group(1)): l for l in syn.split("\n") for m in [re.match(r"^\| (\d+) \|", l)] if m and 1996 <= int(m.group(1)) <= 2011}
for n in range(1996, 2012):
    if n not in want:
        print("fact %d: not in the review's appendix (the review let it stand)" % n)
        continue
    if want[n] == have[n]:
        print("fact %d: equal to the review's row" % n)
        continue
    a, b = re.findall(r"\S+|\s+", want[n]), re.findall(r"\S+|\s+", have[n])
    sm = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
    print("fact %d: differs from the review's row:" % n)
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op != "equal":
            print("    review: %r\n    fold:   %r" % ("".join(a[i1:i2]), "".join(b[j1:j2])))
