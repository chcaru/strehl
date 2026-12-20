"""qf-pinned-auto: one line per render of batch 3: master, the auto line(s), the device's fusion planes, whether the
GPU profile lists the lift's kernel (hl_pin_max), and the per-frame choices in the highlight report.

    python -I summarize.py <tag> ...
"""
import collections
import json
import pathlib
import re
import sys

W = pathlib.Path('C:/strehl-scratch/impl/qf-pinned-auto/work')
for tag in sys.argv[1:]:
    d = W / tag
    info = json.loads((d / 'stack.json').read_text()) if (d / 'stack.json').exists() else {}
    log = (d / 'stack.log').read_text(encoding='utf-8', errors='replace') if (d / 'stack.log').exists() else ''
    auto = re.findall(r'the lift path on (\d+) of (\d+) fused planes.*?the most on a plane (\d+)\)', log)
    planes = re.findall(r'device fusion scratch (\d+) level-0 planes', log)
    prof = [l for l in log.splitlines() if l.startswith('gpu profile')]
    pin_max = sum(l.lstrip().startswith('hl_pin_max ') for l in log.splitlines())
    blend = sum(l.lstrip().startswith('hl_blend ') for l in log.splitlines())
    fused = re.findall(r'highlights      : (\d+) planes fused', log)
    c = collections.Counter()
    rep = d / 'highlight-report.jsonl'
    if rep.exists():
        for line in rep.open(encoding='utf-8'):
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if 'pinned_hue_auto' not in r:
                continue
            a = r['pinned_hue_auto']
            c['none' if a is None else ('lift' if a['lift'] else 'off')] += 1
    print('%-18s exit %s master %s | auto %s | planes %s | fused %s | profile lines %d, with hl_pin_max %d, with '
          'hl_blend %d | report %s | lowest %s GB' % (
              tag, info.get('exit'), (info.get('master_sha256') or 'NONE')[:16], auto or '-', planes or '-',
              fused or '-', len(prof), pin_max, blend, dict(c) or '-', info.get('lowest_available_gb')))
