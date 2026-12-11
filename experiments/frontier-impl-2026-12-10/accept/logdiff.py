"""The log lines one render writes that the other does not, with numbers, paths and times masked.

    python -I logdiff.py <before log.txt> <after log.txt>

Each line has its digits replaced by '#', so a line differing only in a time or a count is the same line; what
remains is a line of a new kind, or one gone. Prints the lines only in each (with their count), and, for the
lines whose masked form is shared but whose text differs, nothing (times differ on every run).
"""
import collections
import re
import sys


def kinds(path):
    c = collections.Counter()
    ex = {}
    for line in open(path, encoding='utf-8', errors='replace'):
        line = line.rstrip('\n')
        if line.startswith('arm ') or not line.strip():
            continue
        k = re.sub(r'[A-Za-z]:\\[^ ]*|\\\\\?\\[^ ]*|/[^ ]*/[^ ]*', '<path>', line)
        k = re.sub(r'\d+', '#', k)
        c[k] += 1
        ex.setdefault(k, line)
    return c, ex


a, ea = kinds(sys.argv[1])
b, eb = kinds(sys.argv[2])
print('only before:')
for k in sorted(set(a) - set(b)):
    print('  %4d  %s' % (a[k], ea[k][:400]))
print('only after:')
for k in sorted(set(b) - set(a)):
    print('  %4d  %s' % (b[k], eb[k][:400]))
print('same kind, count differs:')
for k in sorted(set(a) & set(b)):
    if a[k] != b[k]:
        print('  %4d -> %4d  %s' % (a[k], b[k], eb[k][:200]))
