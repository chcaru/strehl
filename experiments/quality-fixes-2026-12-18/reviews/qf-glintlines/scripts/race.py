"""Point I: how often do library tests other than the thirteen known fail when all run side by side, and with what message? race.py N [arguments of the test program]"""
import re, sys, collections; src = open('G:/strehl-work/qf-review-glintlines/py/rusttests.py', encoding='utf8').read().split('import sys\ndef show')[0]; exec(src)
KNOWN = {l.split()[1] for l in open('G:/strehl-work/qf-glintlines/log/lib.txt', encoding='utf8', errors='replace') if l.startswith('test ') and l.rstrip().endswith('FAILED')}; assert len(KNOWN) == 13; C_ = collections.Counter()
for i in range(int(sys.argv[1])):
    c, s = go('strehl_cli', *sys.argv[2:]); f = [t for t in re.findall(r'^test (\S+) .*FAILED', s, re.M) if t not in KNOWN]; print(i, re.findall(r'test result.*', s)[0][:60], 'beyond the thirteen', len(f), flush=True)
    for t in f:
        at = s.find(f"thread '{t}'"); m = re.search(r"panicked at ([^\n]*)\n([^\n]*)", s[at:at+900]); C_[t, m[2].strip()[:110] if m else '?'] += 1
for (t, m), n in C_.most_common(): print(n, t, '|', m)
