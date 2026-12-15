"""Region-recipe survey: the Markdown table and the counts from survey.json.

  python -I table.py survey.json
"""
import json
import os
import sys


def short(line, n=70):
    if not line:
        return '-'
    text = line[1].split(':', 1)[1].strip()
    if text.startswith('ON'):
        return 'ON'
    if 'region repair is on' in text:
        return 'off: region repair is on'
    if 'colour carry is off' in text:
        return 'off: colour carry is off'
    if text.startswith('NOT APPLIED'):
        return 'not applied: ' + text.split('but', 1)[1].split(';')[0].strip()[:n]
    if text.startswith('off for this render'):
        return 'off: ' + text.split('but', 1)[1].strip()[:n]
    return text[:n]


def main(path):
    rows = [r for r in json.load(open(path, encoding='utf-8')) if r.get('label') != '(not in the catalog)']
    print('| Date | Stack | Run folder | Status | Four-shot | `--region-recipe` (log line 3) | Colour carry (log line) | '
          'Optical restoration (log line) | Recipe: enabled region with a source range |')
    print('| --- | --- | --- | --- | --- | --- | --- | --- | --- |')
    n = dict(affected=[], real=[], unaffected_ps=[], single=[], missing=[])
    for r in rows:
        if r.get('missing'):
            n['missing'].append(r)
            print('| %s | %s | (folder gone) | | | | | | |' % (r['date'], r['label']))
            continue
        ps = r.get('pixel_shift')
        arg = r.get('region_recipe_arg')
        cc, orl = r.get('colour_carry'), r.get('restore')
        rec = ('no regions' if r.get('regions') == 0 else '%d regions' % r.get('regions')) if r.get('recipe_file') else '-'
        if r.get('recipe_file'):
            rec += ': ' + ('yes' if r.get('real_repair') else 'no')
        print('| %s | %s | %s | %s | %s | %s | %s | %s | %s |' % (
            r['date'], r['label'], os.path.basename(r['directory']), r.get('status'), 'yes' if ps else 'no',
            'yes' if arg else ('no' if arg is False else 'not logged'),
            ('%s (%d)' % (short(cc), cc[0])) if cc else '-', ('%s (%d)' % (short(orl), orl[0])) if orl else '-', rec))
        if ps and arg and not r.get('real_repair'):
            n['affected'].append(r)
        elif arg and r.get('real_repair'):
            n['real'].append(r)
        elif ps:
            n['unaffected_ps'].append(r)
        else:
            n['single'].append(r)
    print()
    for k, v in n.items():
        print('%s: %d %s' % (k, len(v), ', '.join('%s %s' % (r.get('date'), r.get('label')) for r in v)
                             if k in ('affected', 'real') else ''))


if __name__ == '__main__':
    main(sys.argv[1])
