"""Link, table and final-newline checks for the documents written on 2026-12-04."""
import os
import re

ROOT = "C:/dev/blog/death-of-software/projects/strehl"
PIPE = re.compile(r"(?<!\\)\|")
for rel in ("docs/proposals/2026-12-specular-subject-quality-plan.md", "experiments/green-scarab-quality-2026-12-04/README.md"):
    s = open(f"{ROOT}/{rel}", encoding="utf-8", newline="").read()
    base = os.path.dirname(f"{ROOT}/{rel}")
    links = re.findall(r"\]\(([^)#]+?)(?:#[^)]*)?\)", s)
    bad = [l for l in links if not l.startswith("http") and not os.path.exists(os.path.normpath(os.path.join(base, l)))]
    one_newline = s.endswith("\n") and not s.endswith("\n\n") and not s.endswith("\r\n\r\n")
    print(rel, "| links", len(links), "missing", bad, "| one final newline:", one_newline, "| lines", len(s.splitlines()), "| CRLF", "\r\n" in s)
    block = []
    for n, ln in enumerate(s.splitlines() + [""], 1):
        t = ln.strip()
        if t.startswith("|"):
            # pipes inside code spans split a row too: count them all
            block.append((n, len(PIPE.findall(t))))
        else:
            if block and len({c for _, c in block}) > 1:
                print("   uneven table near line", block[0][0], [c for _, c in block])
            block = []
    heads = [ln for ln in s.splitlines() if ln.startswith("#")]
    print("   headings:", len(heads))
s = open(f"{ROOT}/docs/agents/milestone-ledger.md", encoding="utf-8", newline="").read()
rows = [ln for ln in s.splitlines() if ln.startswith("| green-scarab-quality")]
print("ledger row pipes:", [len(PIPE.findall(r)) for r in rows], "header pipes: 5 expected | record link exists:",
      os.path.exists(f"{ROOT}/experiments/green-scarab-quality-2026-12-04/README.md"), "| ends CRLF once:", s.endswith("\r\n") and not s.endswith("\r\n\r\n"))
