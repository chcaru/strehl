"""Highlights lane: the numbers each render's log gives, one block per tag.

  python summarise.py <tag> [<tag> ...]  > results/<name>.txt

Reads C:/strehl-scratch/sw/fix2-highlights/out/<tag>/{log.txt,sha256.txt}: master/result sha256,
the reference tiles refused near clipping (and the raised clip, after the fix), whether the optical
restoration was applied and its G line (system -> restored MTF at 0.2/0.3/0.4 cy/px), tone's
subject line (set aside, pinned, diffuse top, white, stops, median placed) and any stepped pin
line, and the highlight summary's hand-over part.
"""
import pathlib
import re
import sys

OUT = pathlib.Path('C:/strehl-scratch/sw/fix2-highlights/out')

for tag in sys.argv[1:]:
    d = OUT / tag
    sha = (d / 'sha256.txt').read_text().split('\n') if (d / 'sha256.txt').exists() else ['?']
    lines = [l.rstrip() for l in open(d / 'log.txt', encoding='utf-8', errors='replace')
             if not l.startswith('STREHL_UI_PROGRESS')]
    print('==', tag)
    print('  master', sha[0], '|', sha[1] if len(sha) > 1 else '')
    for l in lines:
        s = l.strip()
        if s.startswith('reference tiles : ') and ('near clipping' in s or 'fused data' in s):
            print('  ', s[:220])
        elif s.startswith('optical restore : NOT APPLIED'):
            print('  ', s[:260])
        elif s.startswith('optical restore : ON (default'):
            print('   restoration applied')
        elif s.startswith('G: cutoff'):
            m = re.findall(r'([0-9.]+->[0-9.]+) \(([0-9.]+)\)', s)
            print('   G system->restored (target) at 0.2 / 0.3 / 0.4:', m if m else s[:200])
        elif s.startswith('detail          :'):
            print('  ', s[:200])
        elif s.startswith('tone subject    : subject') or s.startswith('tone subject    : the subject'):
            print('  ', s)
        elif s.startswith('tone            :'):
            print('  ', s)
        elif s.startswith('highlights      :') and 'hand-over' in s:
            m = re.search(r'hand-over (.*?); [0-9.]+ s summed', s)
            print('   hand-over', m.group(1) if m else '?')
            m = re.search(r'ratio ([0-9.]+-[0-9.]+);', s)
            print('   ratio', m.group(1) if m else '?')
        elif s.startswith('wall '):
            print('  ', s)
