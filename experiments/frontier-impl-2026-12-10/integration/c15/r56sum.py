"""Summarise r56_15.py's report: one line per step (what the build read, what it did to each file)."""
import json
import sys
from pathlib import Path

work = Path(sys.argv[1])
rep = json.loads((work / 'report.json').read_text(encoding='utf-8'))
print('exe', rep['exe'])
for e in rep['steps']:
    if 'build' not in e:
        print(e['step'])
        continue
    o, f, b = e['opened'], e['files'], e['files_before']
    line = {'step': e['step'], 'read': {k: o[k] for k in ('relief', 'relief_held', 'ground_spots', 'contrast',
                                                          'warnings', 'error', 'load_error')}}
    if e['build'] == 'c15':
        line['look_edit_side_files_byte_for_byte'] = e['after_look_edit_side_files_byte_for_byte']
        line['after_set'] = e['after_set']
        if 'after_dot' in e:
            line['dot'] = e['dot'][1][:120]
            line['after_dot'] = e['after_dot']
            line['exports'] = [e['export_gain_map'][0], e['export_tiff'][0]]
    else:
        line['unchanged'] = {k: v for k, v in e['unchanged'].items()}
        line['dots_later_field'] = [b['dots_later_field'], f['dots_later_field']]
        line['relief'] = [b['relief_value'], f['relief_value'], b['relief_later_field'], f['relief_later_field']]
        line['edits_changed'] = b['edits'] != f['edits']
        line['version'] = e['version'][0]
        line['export'] = e['export'][0]
    line['close'] = e['close']
    line['history'] = [(h['path'], h['exists']) for h in e['history']]
    print(json.dumps(line))
print('catalog.gain-map.json:', (work / 'catalog.gain-map.json').read_text(encoding='utf-8')
      if (work / 'catalog.gain-map.json').exists() else None)
