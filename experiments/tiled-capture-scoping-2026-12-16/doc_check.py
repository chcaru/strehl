"""Structure checks for the scoping document: dashes, width, tables, links, final newline.

Usage:
    python doc_check.py <markdown file>
Exit 0 when clean, 1 when anything is reported.
"""

import os
import re
import sys


def main():
    path = sys.argv[1]
    raw = open(path, "rb").read()
    text = raw.decode("utf-8")
    problems = []
    if not text.endswith("\n") or text.endswith("\n\n"):
        problems.append("file must end in exactly one newline")
    lines = text.split("\n")
    in_table = None
    for i, line in enumerate(lines, 1):
        if "—" in line or "–" in line:
            problems.append(f"{i}: em or en dash")
        if re.search(r"\bwe\b|\bWe\b|\bour\b", line):
            problems.append(f"{i}: 'we'/'our'")
        if not line.startswith("|") and len(line) > 110 and "](" not in line:
            problems.append(f"{i}: {len(line)} columns")
        if line.startswith("|"):
            cells = len(re.findall(r"(?<!\\)\|", line)) - 1
            if in_table is None:
                in_table = cells
            elif cells != in_table:
                problems.append(f"{i}: table row has {cells} cells, header {in_table}")
            if re.search(r"\|\s*\|", line):
                problems.append(f"{i}: empty cell")
        else:
            in_table = None
        for target in re.findall(r"\]\(([^)]+)\)", line):
            if target.startswith("http"):
                continue
            t = target.split("#")[0]
            full = os.path.normpath(os.path.join(os.path.dirname(path), t))
            if not os.path.exists(full):
                problems.append(f"{i}: missing link target {target}")
    for p in problems:
        print(p)
    print(f"{len(problems)} problems")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
