"""qf-restack, the replacement: snapshot and backup of four projects before anything is written.

For each project (catalog stack node): the listing (name, size, mtime) of each of its run folders and of its
capture folder; SHA-256 of the newest run's master, result and edits, and of every export the library records
for the project that is on disk. Then copies (never moves) of the newest master, its edits and every such
export into <backup>/<subject>/, each verified by SHA-256.

    python -I backup.py <projects.json copy> <backup dir> <out json>
"""
import hashlib
import json
import os
import pathlib
import shutil
import sys

PROJECTS = {77: 'green-scarab', 68: 'glitter-weevil', 78: 'green-gold-scarab', 82: 'butterfly'}


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 24), b''):
            h.update(c)
    return h.hexdigest()


def plain(p):
    return p[4:] if p.startswith('\\\\?\\') else p


def listing(d):
    d = pathlib.Path(d)
    return [(p.name, p.stat().st_size, p.stat().st_mtime_ns) for p in sorted(d.iterdir()) if p.is_file()]


d = json.load(open(sys.argv[1], encoding='utf-8'))
backup = pathlib.Path(sys.argv[2])
nodes = {n['id']: n for n in d['nodes']}
versions = {v['id']: v for v in d['photo_versions']}
report = {}
for nid, subject in PROJECTS.items():
    n = nodes[nid]
    runs = [plain(r) for r in n['revisions']]
    capture = plain(n['stack']['source'])
    newest = runs[-1]
    exports = []
    for e in d['photo_exports']:
        v = versions.get(e['version'])
        if v and v['owner'].get('stack') == nid and os.path.exists(e['path']):
            exports.append(e['path'])
    entry = {'node': nid, 'name': n['name'], 'runs': runs, 'newest_run': newest, 'capture': capture,
             'run_listings': {r: listing(r) for r in runs if os.path.isdir(r)},
             'capture_listing_count': None, 'files': {}}
    cl = listing(capture)
    entry['capture_listing_count'] = len(cl)
    entry['capture_listing'] = cl
    dest = backup / subject
    dest.mkdir(parents=True, exist_ok=True)
    to_copy = [os.path.join(newest, 'master.tiff'), os.path.join(newest, 'result.strehl-edits.json')] + exports
    for src in to_copy:
        h = sha(src)
        target = dest / pathlib.Path(src).name
        if target.exists():
            raise SystemExit('backup target exists: %s' % target)
        shutil.copy2(src, target)
        h2 = sha(target)
        entry['files'][src] = {'bytes': os.path.getsize(src), 'mtime_ns': os.stat(src).st_mtime_ns, 'sha256': h,
                               'backup': str(target), 'backup_verified': h == h2}
        print(subject, pathlib.Path(src).name, os.path.getsize(src), h[:16], 'copy verified' if h == h2 else 'COPY DIFFERS',
              flush=True)
    for r in runs:
        r_result = os.path.join(r, 'result.tiff')
        if os.path.exists(r_result) and r == newest:
            entry['files'][r_result] = {'bytes': os.path.getsize(r_result), 'sha256': sha(r_result)}
    report[subject] = entry
pathlib.Path(sys.argv[3]).write_text(json.dumps(report, indent=1), encoding='utf-8')
print('written', sys.argv[3])
