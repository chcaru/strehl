"""Structure of SYNTHESIS against its copy at main c54f5895f: headings, anchors, the changed lines,
pipes per changed table row, ASCII in added text, line endings and the final newline.

    python -I structure.py <SYNTHESIS at the base> <SYNTHESIS now>     (exit 0 when every check holds)
"""
import difflib
import io
import re
import sys

base_raw = io.open(sys.argv[1], encoding="utf-8", newline="").read()
now_raw = io.open(sys.argv[2], encoding="utf-8", newline="").read()
ok = True


def say(cond, msg):
    global ok
    ok &= bool(cond)
    print("%-5s %s" % ("ok" if cond else "FAIL", msg))


for name, raw in (("base", base_raw), ("now", now_raw)):
    crlf = raw.count("\r\n")
    say(raw.count("\r") == crlf, "%s: no bare CR (%d CRLF, %d lines)" % (name, crlf, raw.count("\n")))
base = base_raw.replace("\r\n", "\n")
now = now_raw.replace("\r\n", "\n")
say(now.endswith("\n") and not now.endswith("\n\n"), "one final newline")
hb = [l for l in base.split("\n") if l.startswith("#")]
hn = [l for l in now.split("\n") if l.startswith("#")]
say(hb == hn, "headings identical (%d and %d)" % (len(hb), len(hn)))
ab = re.findall(r"<a id=|\{#", base)
an = re.findall(r"<a id=|\{#", now)
say(ab == an, "explicit anchors: %d before, %d now" % (len(ab), len(an)))
bl, nl = base.split("\n"), now.split("\n")
added = [l[1:] for l in difflib.unified_diff(bl, nl, lineterm="", n=0) if l.startswith("+") and not l.startswith("+++")]
removed = [l[1:] for l in difflib.unified_diff(bl, nl, lineterm="", n=0) if l.startswith("-") and not l.startswith("---")]
print("      changed lines: %d added, %d removed" % (len(added), len(removed)))
for l in removed:
    print("      removed: %s" % l[:90])
for l in added:
    m = re.match(r"^\| (\d+) \|", l)
    if m:
        k = len(re.findall(r"(?<!\\)\|", l))
        say(k == 5, "row %s: %d unescaped pipes" % (m.group(1), k))
    say(all(ord(c) < 128 for c in l), "ASCII only: %s" % l[:60])
raise SystemExit(0 if ok else 1)
