"""The two additions to existing text that the fold's review asked for (`reviews/fold.md`, "The column
order" and "Facts 1820 and 1159"), in the words it gave:

1. a pointer, not an amendment, at the end of fact 1820's last cell, toward fact 2011;
2. a column-order paragraph at the end of section 4's numbering note.

Neither changes a number, a label or a claim of the older text. Line endings are kept as read.

    python -I annotate.py           # apply (refuses to apply twice)
    python -I annotate.py --check   # assert both are present exactly once; writes nothing
"""
import io
import re
import sys
from pathlib import Path

P = Path(__file__).resolve().parents[3] / "docs" / "research" / "SYNTHESIS.md"

POINTER = (" **POINTER (fact 2011), not an amendment:** on today's fold, after fact 1983's ensemble gate, lane "
           "step-thin measured the opposite direction on four rig stacks: every second plane raised B3 noise "
           "power in defocused areas 1.6 to 2.0 times (restoration off). This row's flat-field protocol was "
           "not re-run, so whether its criterion now passes is UNVERIFIED.")

NOTE_AFTER = "> by M15's renumbered items, so a new block must not start there."
NOTE = [
    ">",
    "> **Column order.** New rows follow the header, `| # | Fact | Consequence | Source |`, with the label in",
    "> the source column. Facts 1477 to 1995 put the label (and sometimes a milestone) before the source and",
    "> the fact; read them by content, and do not copy that order.",
]


def unescaped_pipes(line):
    return len(re.findall(r"(?<!\\)\|", line))


def main():
    raw = io.open(P, encoding="utf-8", newline="").read()
    eol = "\r\n" if "\r\n" in raw else "\n"
    lines = raw.replace("\r\n", "\n").split("\n")
    i1820 = [i for i, l in enumerate(lines) if l.startswith("| 1820 |")]
    assert len(i1820) == 1
    row = lines[i1820[0]]
    inote = [i for i, l in enumerate(lines) if l == NOTE_AFTER]
    assert len(inote) == 1
    has_pointer = POINTER in row
    has_note = lines[inote[0] + 1: inote[0] + 1 + len(NOTE)] == NOTE
    if "--check" in sys.argv[1:]:
        assert has_pointer and row.endswith(POINTER + " |"), "pointer missing or not at the end of fact 1820"
        assert has_note, "column-order note missing"
        assert sum(l.count("**POINTER (fact 2011)") for l in lines) == 1
        assert sum(1 for l in lines if l.startswith("> **Column order.**")) == 1
        assert unescaped_pipes(row) == 5, unescaped_pipes(row)
        print("annotate --check: pointer on fact 1820 and the column-order note present once each")
        return 0
    assert not has_pointer and not has_note, "already applied"
    before = unescaped_pipes(row)
    assert row.endswith(" |")
    lines[i1820[0]] = row[:-2] + POINTER + " |"
    assert unescaped_pipes(lines[i1820[0]]) == before == 5
    lines[inote[0] + 1: inote[0] + 1] = NOTE
    io.open(P, "w", encoding="utf-8", newline="").write("\n".join(lines).replace("\n", eol))
    print("pointer appended to fact 1820; column-order note added after the numbering note's last line")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
