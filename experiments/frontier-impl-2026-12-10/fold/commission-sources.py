"""Red control for check-sources.py: a planted wrong revision and a lane-branch revision must fail."""
import importlib.util
import sys
from pathlib import Path

WT = Path(sys.argv[1])
spec = importlib.util.spec_from_file_location(
    "cs", WT / "experiments" / "frontier-impl-2026-12-10" / "check-sources.py")
cs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cs)

cases = {
    "older main revision (file changed since)": {1: "x (`gate-windows.md` @ c2dd82664)"},
    "lane commit, not first-parent": {1: "x (`gate-windows.md` @ 6b93fa99a)"},
    "right revision (control)": {1: "x (`gate-windows.md` @ 809d464c9)"},
}
expect = [1, 1, 0]
ok = True
for (name, planted), want in zip(cases.items(), expect):
    cs.sources = lambda planted=planted: planted
    got = cs.main()
    print("%-42s expect %d got %d %s" % (name, want, got, "ok" if got == want else "***"))
    ok &= got == want
print("COMMISSION", "PASSED" if ok else "FAILED")
raise SystemExit(0 if ok else 1)
