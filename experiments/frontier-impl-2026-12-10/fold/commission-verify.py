"""Red control for fold-synthesis.py --verify: the folded file passes; a one-character edit to a new
row, a dropped row and a duplicated row each fail. Reads the working SYNTHESIS; writes nothing.

    python -I commission-verify.py <worktree>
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
text = io.open(fold.P, encoding="utf-8", newline="").read().replace("\r\n", "\n")
row = next(l for l in text.split("\n") if l.startswith("| 2003 |"))


def run(name, t, expect_fail):
    try:
        fold.verify(t)
        failed, why = False, ""
    except AssertionError as e:
        failed, why = True, str(e)
    ok = failed == expect_fail
    print("%-28s expect=%s got=%s %s %s" % (name, "FAIL" if expect_fail else "PASS",
                                          "FAIL" if failed else "PASS", "ok" if ok else "***", why))
    return ok


r = [run("folded file", text, False),
     run("one character changed", text.replace(row, row.replace("900 s", "800 s")), True),
     run("row dropped", text.replace(row + "\n", ""), True),
     run("row duplicated", text.replace(row, row + "\n" + row), True)]
print("COMMISSION", "PASSED" if all(r) else "FAILED", "%d/%d" % (sum(r), len(r)))
raise SystemExit(0 if all(r) else 1)
