"""Region-recipe survey (lane restore-short, 2026-12-14): every run in the owner's library, read only.

  python -I survey.py <catalog projects.json> <out.json>

For each run of the desktop's catalog (`runs`), and each result folder beside them that the catalog does not list,
reads only:
- render.log: the "Arguments:" line (was `--region-recipe` passed), the last "colour carry    :" line, the restoration's
  outcome (the last "optical restore :" line that is ON with a target, NOT APPLIED or off), and whether the stack is
  a pixel-shift stack (a "pixel shift     : REMOSAIC" line);
- region-recipe.json, when present: the recipe the run was given; whether any region is enabled with a source_range
  (a real repair).
Nothing is written anywhere but <out.json>.
"""
import datetime
import json
import os
import pathlib
import sys


def strip(p):
    return p[4:] if p.startswith('\\\\?\\') else p


def last(lines, prefix, pred=lambda l: True):
    hit = None
    for i, l in enumerate(lines):
        if l.startswith(prefix) and pred(l):
            hit = (i + 1, l.rstrip())
    return hit


def survey_run(directory, created=None, label=None, source=None, status=None):
    d = pathlib.Path(directory)
    row = dict(directory=str(d), label=label, source=source, status=status, created=created,
               date=datetime.datetime.fromtimestamp(created).strftime('%Y-%m-%d %H:%M') if created else None)
    log = d / 'render.log'
    row['log'] = log.exists()
    if log.exists():
        lines = log.read_text(encoding='utf-8', errors='replace').splitlines()
        args = next(((i + 1, l) for i, l in enumerate(lines[:20]) if l.startswith('Arguments:')), None)
        row['arguments_line'] = args[0] if args else None
        row['region_recipe_arg'] = None if args is None else ('--region-recipe' in args[1])
        row['pixel_shift'] = any(l.startswith('pixel shift     : REMOSAIC') for l in lines)
        cc = last(lines, 'colour carry    :')
        row['colour_carry'] = cc
        orl = last(lines, 'optical restore :', lambda l: (' -- target' in l) or ('NOT APPLIED' in l)
                   or ('off for this render' in l))
        row['restore'] = orl
        row['version'] = next((l.strip() for l in lines[:60] if 'desktop-' in l and ('strehl' in l.lower())), None)
    rec = d / 'region-recipe.json'
    row['recipe_file'] = rec.exists()
    if rec.exists():
        r = json.loads(rec.read_text(encoding='utf-8'))
        regions = r.get('regions') or []
        row['regions'] = len(regions)
        row['real_repair'] = any(x.get('enabled') and x.get('source_range') is not None for x in regions)
        row['recipe_keys'] = sorted(r.keys())
    return row


def main(catalog, out):
    cat = json.loads(pathlib.Path(catalog).read_text(encoding='utf-8'))
    rows, seen = [], set()
    for r in cat['runs']:
        d = strip(r['directory'])
        seen.add(os.path.normcase(os.path.abspath(d)))
        if not os.path.isdir(d):
            rows.append(dict(directory=d, label=r.get('label'), created=r.get('created'), status=r.get('status'),
                             missing=True,
                             date=datetime.datetime.fromtimestamp(r['created']).strftime('%Y-%m-%d %H:%M')))
            continue
        rows.append(survey_run(d, r.get('created'), r.get('label'), strip(r.get('source') or ''), r.get('status')))
    # The library's own folders only (the owner's Pictures and Downloads), not a developer's checkout.
    for parent in sorted({os.path.dirname(strip(r['directory'])) for r in cat['runs']}):
        if os.path.isdir(parent) and parent.lower().startswith('c:\\users\\'):
            for name in sorted(os.listdir(parent)):
                p = os.path.join(parent, name)
                if name.startswith('strehl-') and os.path.isdir(p) and os.path.normcase(os.path.abspath(p)) not in seen:
                    rows.append(survey_run(p, label='(not in the catalog)'))
    pathlib.Path(out).write_text(json.dumps(rows, indent=1) + '\n', encoding='utf-8')
    for r in rows:
        if r.get('missing'):
            print(r['date'], r['label'], 'MISSING', r['directory'])
            continue
        print(r.get('date'), r.get('status'), r.get('label'), os.path.basename(r['directory']),
              'arg' if r.get('region_recipe_arg') else ('-' if r.get('region_recipe_arg') is False else '?'),
              'ps' if r.get('pixel_shift') else 'no-ps',
              (r.get('colour_carry') or (0, ''))[1][18:60],
              (r.get('restore') or (0, ''))[1][18:70],
              'recipe' if r.get('recipe_file') else '', 'REAL' if r.get('real_repair') else '')


if __name__ == '__main__':
    main(*sys.argv[1:3])
