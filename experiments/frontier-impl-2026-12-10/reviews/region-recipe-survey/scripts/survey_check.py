"""Review of the region-recipe survey: the owner's catalog and run logs, read only.

Prints per run: created, label, status, four-shot, --region-recipe on the argument line, colour carry and optical
restore states (last lines), recipe regions; then counts; then for each stack the runs in order and which run the
catalog's photo_exports / photo_versions / selected point at.
"""
import json
import os
import pathlib
import re
import datetime

p = pathlib.Path(os.environ['LOCALAPPDATA']) / 'strehl' / 'projects.json'
cat = json.loads(p.read_text(encoding='utf-8'))
runs = cat['runs']


def clean(s):
    return s.replace('\\\\?\\', '').replace('\\?\\', '') if s else s


rows = []
for r in runs:
    d = pathlib.Path(clean(r['directory']))
    row = dict(dir=d.name, label=r['label'], status=r['status'], created=r['created'],
               when=datetime.datetime.fromtimestamp(r['created']).strftime('%Y-%m-%d %H:%M'), exists=d.is_dir())
    log = d / 'render.log'
    if log.is_file():
        lines = log.read_text(encoding='utf-8', errors='replace').splitlines()
        args = lines[2] if len(lines) > 2 else ''
        row['recipe_arg'] = '--region-recipe' in args
        row['any_recipe_arg_line'] = next((i + 1 for i, l in enumerate(lines[:20]) if '--region-recipe' in l), None)
        row['four_shot'] = any(l.startswith('pixel shift     : REMOSAIC') for l in lines)
        cc = [l for l in lines if l.startswith('colour carry    :')]
        orl = [l for l in lines if l.startswith('optical restore :') and (' ON' in l or 'NOT APPLIED' in l or ': off' in l)]
        row['carry'] = cc[-1][18:70] if cc else '-'
        row['restore'] = orl[-1][18:80] if orl else '-'
        b = [l for l in lines[:15] if 'build' in l.lower()]
        row['build'] = b[0][:90] if b else ''
    rec = d / 'region-recipe.json'
    if rec.is_file():
        rj = json.loads(rec.read_text(encoding='utf-8'))
        regs = rj.get('regions', [])
        row['regions'] = len(regs)
        row['real'] = sum(1 for g in regs if g.get('enabled', True) and g.get('source_range'))
    rows.append(row)
for r in rows:
    print('%s %-34s %-32s %-9s 4s=%s arg=%s(line %s) carry=%s | restore=%s | regions=%s real=%s' % (
        r['when'], r['label'][:34], r['dir'], r['status'], r.get('four_shot'), r.get('recipe_arg'),
        r.get('any_recipe_arg_line'), r.get('carry', '')[:28], r.get('restore', '')[:40], r.get('regions'),
        r.get('real')))
print('runs', len(rows), 'with folder', sum(r['exists'] for r in rows))
fs = [r for r in rows if r.get('four_shot')]
print('four-shot', len(fs), 'of them with --region-recipe', sum(bool(r.get('recipe_arg')) for r in fs),
      'carry off', sum(r.get('carry', '').startswith('off') for r in fs))
print('single-shot (folder, not four-shot)', sum(1 for r in rows if r['exists'] and not r.get('four_shot')))
print('top-level keys', list(cat.keys()))
for k in ('selected', 'photo_versions', 'photo_exports', 'export_directories'):
    v = cat.get(k)
    s = json.dumps(v)
    print(k, type(v).__name__, len(v) if hasattr(v, '__len__') else '', s[:600])
