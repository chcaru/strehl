"""Round 4: every `LoadedPhoto { .. }` literal gains `spots: Default::default()` after its last field."""
import glob
import re

for p in sorted(glob.glob('crates/strehl-ui/src/*.rs')):
    s = open(p, encoding='utf-8').read()
    inserts = []
    for m in re.finditer(r'LoadedPhoto \{', s):
        before = s[max(0, m.start() - 11):m.start()]
        if before.endswith('struct ') or before.endswith('-> '):
            continue
        depth, j = 1, m.end()
        while depth:
            depth += {'{': 1, '}': -1}.get(s[j], 0)
            j += 1
        close = j - 1
        if 'spots' in s[m.end():close]:
            continue
        last = close - 1
        while s[last].isspace():
            last -= 1
        line_start = s.rfind('\n', 0, last) + 1
        indent = re.match(r'[ \t]*', s[line_start:]).group(0)
        comma = '' if s[last] == ',' else ','
        inserts.append((last + 1, f'{comma}\n{indent}spots: Default::default(),'))
    if inserts:
        for at, text in reversed(inserts):
            s = s[:at] + text + s[at:]
        open(p, 'w', encoding='utf-8', newline='\n').write(s)
        print(len(inserts), p)
