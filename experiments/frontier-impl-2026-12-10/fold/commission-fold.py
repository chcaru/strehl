"""Red controls for fold-synthesis.py's checks: each planted case must fail, the clean copy must pass.

    python -I commission-fold.py <worktree> <SYNTHESIS before the fold>
The second argument is main's SYNTHESIS (`git show c54f5895f:docs/research/SYNTHESIS.md`), not the
folded file. Nothing is written.
"""
import importlib.util
import io
import sys
from pathlib import Path

WT = Path(sys.argv[1])
spec = importlib.util.spec_from_file_location(
    "fold", WT / "experiments" / "frontier-impl-2026-12-10" / "fold-synthesis.py")
fold = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fold)

base = io.open(sys.argv[2], encoding="utf-8", newline="").read().replace("\r\n", "\n")
anchor_line = next(l for l in base.split("\n") if l.startswith("| 1995 |"))


def run(name, text, expect_fail):
    try:
        fold.checks(text)
        fold.build_rows()
        failed = False
        why = ""
    except AssertionError as e:
        failed = True
        why = str(e)
    ok = failed == expect_fail
    print("%-44s expect=%s got=%s %s  %s" % (name, "FAIL" if expect_fail else "PASS",
                                             "FAIL" if failed else "PASS", "ok" if ok else "***", why))
    return ok


results = []
results.append(run("clean copy", base, False))
results.append(run("fact 1996 already a row", base.replace(anchor_line, anchor_line + "\n| 1996 | x | y | z |"), True))
# a new discipline numbered 2003 in section 5
i5 = base.index("\n## 6. ")
results.append(run("discipline 2003 exists", base[:i5] + "\n2003. **planted.**\n" + base[i5:], True))
# a question numbered 2010 at the end
results.append(run("question 2010 exists", base + "2010. planted question\n", True))
# content already folded: the first fact's opening placed in a section-4 row
head = fold.NEW_FACTS[3][1][:120]
results.append(run("fact 1999 already folded by content",
                   base.replace(anchor_line, anchor_line.replace("| MEASURED |", "| MEASURED | " + head, 1)), True))
# the anchor row not last in the table
results.append(run("anchor not the last row", base.replace(anchor_line, anchor_line + "\n| 1995a | x | y | z |"), True))
# a pipe inside a fact's text
saved = fold.NEW_FACTS[0]
fold.NEW_FACTS[0] = (saved[0], saved[1] + " a | b", saved[2])
results.append(run("unescaped pipe in a new row", base, True))
fold.NEW_FACTS[0] = saved
print("COMMISSION", "PASSED" if all(results) else "FAILED", "%d/%d" % (sum(results), len(results)))
raise SystemExit(0 if all(results) else 1)
