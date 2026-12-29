"""Round five: the lines of main's program and the head's for my 26 questions, the setting off, eight times: what differs, if anything does?"""
import re
s = open(r'G:\strehl-work\tb-review-history-on\probes\cli.py', encoding='utf-8').read(); a = s.index("def heal("); b = s.index("def set_("); c = s.index("# the model"); d = s.index("(a, ta), (b, tb)")
exec(s[s.index("from kit"):a] + s[a:b].split('run = made')[0] + s[c:d])
G = lambda t: [{k: v for k, v in json.loads(l).items() if k not in ('at', 'check', 'prev')} for l in t.splitlines()]; bad = 0
for i in range(8):
    (_, ta), (_, tb) = talk(MAIN, f'{i}a'), talk(HEAD, f'{i}b'); bad += G(ta) != G(tb)
say('eight times, all fields but the clock and the checks that come of it: differing', bad); say('lines', len(G(ta)))
