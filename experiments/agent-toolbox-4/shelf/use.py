"""Which shared script did the lanes of a round use, and what named it to them?
Counts, for each script in scripts/: the lanes and reviews of the round of 2026-12-18 whose texts hold its path, and
the briefs that hold its name. Then: the scripts that say they were copied, and the lanes named beside those words.
Run from any folder:   python -B use.py REPO BRIEFS     (BRIEFS: the root's folder of *brief.md files, not in Git)
Blind to a script called by its bare name. The number of briefs was 55 for the note; later briefs change that column.
"""
import os
import re
import sys

repo, briefdir = sys.argv[1:3]
rnd = os.path.join(repo, 'experiments', 'quality-fixes-2026-12-18')


def read(p):
    with open(p, encoding='utf8', errors='ignore') as f:
        return f.read()


texts = {}
for d, _, fs in os.walk(rnd):
    for f in fs:
        if f.endswith(('.py', '.ps1', '.md', '.sh')):
            p = os.path.join(d, f)
            texts[os.path.relpath(p, rnd).replace(os.sep, '/')] = read(p)
briefs = {f: read(os.path.join(briefdir, f)) for f in os.listdir(briefdir) if f.endswith('brief.md')}


def lane(p):
    parts = p.split('/')
    if parts[0] == 'reviews':
        return 'review ' + os.path.splitext(parts[1])[0] if len(parts) > 1 else 'reviews'
    return os.path.splitext(parts[0])[0]


print(len(texts), 'texts of the round,', len({lane(p) for p in texts}), 'lanes and reviews,',
      len(briefs), 'briefs')
ag, co = read(os.path.join(repo, 'AGENTS.md')), read(os.path.join(repo, 'CONTRIBUTING.md'))
rows = []
for s in sorted(os.listdir(os.path.join(repo, 'scripts'))):
    if not s.endswith(('.py', '.ps1')):
        continue
    names = [p for p, t in texts.items() if 'scripts/' + s in t or 'scripts\\' + s in t]
    # a lane may have its own scripts/<same name>: drop those
    own = {lane(p) for p in texts if p.endswith('/scripts/' + s)}
    lanes = {lane(p) for p in names} - own
    rows.append((len(lanes), sum(s in t for t in briefs.values()), s in ag, s in co, s))
print(f"{'lanes':>6}{'briefs':>7} AGENTS CONTRIB script")
for r in sorted(rows, reverse=True):
    print(f"{r[0]:>6}{r[1]:>7} {'yes' if r[2] else '.':>6} {'yes' if r[3] else '.':>7} {r[4]}")

copied = re.compile(r'(copied|copy of|adapted|taken) (from|after|of)?', re.I)
src = re.compile(r'(qf-[a-z0-9-]+|scripts/[a-z0-9_-]+\.(?:py|ps1))')
n = lanes_named = 0
frm = {}
for p, t in texts.items():
    if not p.endswith('.py'):
        continue
    head = '\n'.join(t.splitlines()[:25])
    m = copied.search(head)
    if not m:
        continue
    n += 1
    near = head[max(0, m.start() - 160):m.end() + 200]
    who = {w for w in src.findall(near) if w != lane(p)}
    if who:
        lanes_named += 1
    for w in who:
        frm[w] = frm.get(w, 0) + 1
print(n, 'python files say they are copied or adapted;', lanes_named, 'name another lane near by')
for w, c in sorted(frm.items(), key=lambda x: -x[1])[:25]:
    print(f'{c:>4} {w}')
