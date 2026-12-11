"""Normalize clippy / test / fmt logs into comparable lists.

python -I lints.py clippy <log>   -> "file:line  message" per finding (sorted)
python -I lints.py tests <log>    -> failing test names (sorted) and the totals
python -I lints.py fmt <log>      -> files with differences (sorted)
"""
import posixpath
import re
import sys


def norm(f):
    f = f.replace('\\', '/').replace('//?/', '')
    if 'wt/integration/' in f:
        f = f.split('wt/integration/', 1)[1]
    return posixpath.normpath(f)

kind, path = sys.argv[1], sys.argv[2]
text = open(path, encoding='utf-8', errors='replace').read().splitlines()
out = []
if kind == 'clippy':
    msg = None
    for line in text:
        m = re.match(r'^(error|warning)(\[\w+\])?: (.*)$', line)
        if m:
            msg = m.group(3)
            if msg.startswith(('build failed', 'could not compile', 'aborting')) or re.match(r'\d+ (warnings|errors)', msg):
                msg = None
            continue
        m = re.match(r'^\s+--> (.*?):(\d+):\d+$', line)
        if m and msg:
            out.append('%s:%s  %s' % (norm(m.group(1)), m.group(2), msg))
            msg = None
    out = sorted(set(out))
elif kind == 'tests':
    fails = set()
    passed = failed = ignored = 0
    for line in text:
        m = re.match(r'^test (\S+) \.\.\. FAILED', line)
        if m:
            fails.add(m.group(1))
        m = re.match(r'^test result: \w+\. (\d+) passed; (\d+) failed; (\d+) ignored', line)
        if m:
            passed += int(m.group(1)); failed += int(m.group(2)); ignored += int(m.group(3))
        m = re.match(r'^error: (.*)$', line)
        if m:
            out.append('ERROR ' + m.group(1))
    out = ['TOTAL passed %d failed %d ignored %d' % (passed, failed, ignored)] + out + sorted(fails)
elif kind == 'fmt':
    files = set()
    for line in text:
        m = re.match(r'^Diff in (.*?)(:\d+)?:$', line) or re.match(r'^Diff in (.*?) at line \d+:$', line)
        if m:
            files.add(norm(m.group(1)))
    out = sorted(files)
print('\n'.join(out))
