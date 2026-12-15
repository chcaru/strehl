"""Which run each export of the two affected stacks came from (catalog, read only), and the files on disk."""
import datetime
import json
import os
import pathlib

cat = json.loads((pathlib.Path(os.environ['LOCALAPPDATA']) / 'strehl' / 'projects.json').read_text(encoding='utf-8'))
run_label = {r['directory'].split('\\')[-1]: r['label'] for r in cat['runs']}
ver = {v['id']: v for v in cat['photo_versions']}
stacks = ('stack-1795460665629-8651', 'stack-1796268703331-23913')
print('versions per stack:')
for v in cat['photo_versions']:
    run = v['owner'].get('run', '').split('\\')[-1]
    if run_label.get(run) in stacks:
        print('  version', v['id'][:8], run, run_label[run], v.get('name'),
              datetime.datetime.fromtimestamp(v['created']).strftime('%Y-%m-%d %H:%M'))
print('exports of those stacks:')
for e in cat['photo_exports']:
    v = ver.get(e['version'])
    run = v['owner'].get('run', '').split('\\')[-1] if v else '?'
    if run_label.get(run) in stacks:
        p = pathlib.Path(e['path'])
        on = p.stat() if p.exists() else None
        print('  %s  %s  run %s  exported %s  on disk %s' % (
            run_label[run][-5:], e['path'], run, datetime.datetime.fromtimestamp(e['created']).strftime('%Y-%m-%d %H:%M'),
            'size %d mtime %s' % (on.st_size, datetime.datetime.fromtimestamp(on.st_mtime).strftime('%Y-%m-%d %H:%M'))
            if on else 'missing'))
print('latest export overall', datetime.datetime.fromtimestamp(max(e['created'] for e in cat['photo_exports'])))
for d in (r'D:\edited\macro\insects',):
    for f in sorted(pathlib.Path(d).glob('*')):
        if 'weevil' in f.name.lower() or 'scarab' in f.name.lower() or 'golden' in f.name.lower():
            st = f.stat()
            print('  disk', f.name, st.st_size, datetime.datetime.fromtimestamp(st.st_mtime).strftime('%Y-%m-%d %H:%M'))
