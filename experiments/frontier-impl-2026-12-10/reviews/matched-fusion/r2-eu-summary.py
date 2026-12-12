"""Second review: summarise F-A's log lines (mean e/u, share) and the four-shot group line of each probe render.

    python -I r2-eu-summary.py <render root> <tag> [...]
"""
import pathlib
import re
import sys

root = pathlib.Path(sys.argv[1])
for tag in sys.argv[2:]:
    text = (root / tag / 'log.txt').read_text(encoding='utf-8', errors='replace').splitlines()
    groups = [l for l in text if l.startswith('four-shot groups')]
    exact = [l for l in text if 'exact' in l.lower() and ('assembl' in l.lower()) and not l.startswith('STREHL')]
    mf = [l for l in text if re.match(r'^matched fine\s+: level [01] slot 1:', l)]
    print('==', tag)
    if groups:
        print('  ', groups[-1][:230])
    for l in exact[-2:]:
        print('   exact:', l.strip()[:200])
    for l in mf[-2:]:
        m = re.search(r'(level \d).*mean share ([\d.]+).*mean e/u ([\d.]+)', l)
        print('   %s share %s e/u %s' % m.groups())
