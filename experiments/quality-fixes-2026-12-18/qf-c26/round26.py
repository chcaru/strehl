"""Candidate 26, rule 56 with desktops that save: headless, scratch catalogue and settings, no stacking.

    python -B round26.py round <fresh work dir>          (after shots26.py; it starts from the catalogue that run left)

shots26.py's own round trip compared nothing: an offscreen picture saves no file. Here each desktop starts without a window
on the catalogue the one before it left, and is shut down through the control interface, which saves.
    a: 25, 24, 25 on the catalogue candidate 26 wrote when it stacked the close-up
    b: 24, 25, 24 on a catalogue candidate 24 makes itself by importing the same capture (read only)
    c: control: the same catalogue with another format number, to see what a refusal looks like
After each step: was the file written, and is its content (parsed) equal to what the step found?
"""
import hashlib, json, pathlib, shutil, sys, time      # noqa: E401
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import desk26 as D      # noqa: E402   (reads sys.argv: phase and work folder)

R, work = D.R, D.work
UI, OLD = D.NEW / 'Strehl.exe', D.OLD / 'Strehl.exe'
RUN = pathlib.Path('C:/strehl-scratch/impl/rig/caps/night11/product/stack-1797591159745-115392')
SRC = pathlib.Path('C:/strehl-scratch/impl/qf-c26/desk/shots')
work.mkdir(parents=True); D.local.mkdir()
settings = work / 'capture.json'
settings.write_text(json.dumps({'controller': 'http://127.0.0.1:9', 'pairing_key': '0' * 48, 'lan': '127.0.0.0/8',
                                'receiver_config': str(work / 'receiver.json')}), encoding='utf-8')
(work / 'receiver.runs.json').write_text('{}', encoding='utf-8')
rows = []


def step(name, exe, cat, *open_with):
    before = cat.read_bytes() if cat.exists() else None
    stamp = cat.stat().st_mtime_ns if cat.exists() else None
    session = work / ('session-' + name) / 'ready.json'
    session.parent.mkdir()
    rc, _, e = D.ctl(exe, session, 'launch', *open_with, '--output-dir', str(work / 'results'), '--catalog', str(cat),
                     '--capture-settings', str(settings), timeout=180)
    row = dict(step=name, exe='c26' if exe == UI else 'c24', launch=rc, launch_error=e.strip()[-300:])
    if rc == 0:
        try:
            time.sleep(8)
            _, s = D.snap(exe, session)
            row.update(error=s.get('error'), checks=len((s.get('diagnostics') or {}).get('checks') or []),
                       notices=[str(s[k])[:200] for k in s if 'warn' in k or 'notice' in k])
        finally:
            row['closed'] = D.shut(exe, session)
    after = cat.read_bytes() if cat.exists() else None
    row.update(written=after is not None and cat.stat().st_mtime_ns != stamp, bytes=len(after or b''),
               sha=hashlib.sha256(after or b'').hexdigest()[:16],
               content_equal=before is not None and after is not None and json.loads(before) == json.loads(after),
               beside=sorted(p.name for p in cat.parent.iterdir() if p != cat))
    rows.append(row); D.log(json.dumps(row))


before = R.listing(RUN)
ticket = R.acquire('round')
try:
    master = sorted((SRC / 'results').glob('*/master.tiff'))[-1].parent
    a = work / 'cat-a' / 'c.projects.json'; a.parent.mkdir(); shutil.copyfile(SRC / 'cat-stack' / 'c.projects.json', a)
    for n, exe in (('a1-c26', UI), ('a2-c24', OLD), ('a3-c26', UI)): step(n, exe, a, '--open-run', str(master))
    b = work / 'cat-b' / 'c.projects.json'; b.parent.mkdir()
    step('b1-c24', OLD, b, '--source', str(RUN)); step('b2-c26', UI, b); step('b3-c24', OLD, b)
    c = work / 'cat-c' / 'c.projects.json'; c.parent.mkdir()
    d = json.loads(a.read_text(encoding='utf-8')); d['format'] += 900; c.write_text(json.dumps(d), encoding='utf-8')
    step('c-control-c26', UI, c, '--open-run', str(master))
except Exception as ex:
    rows.append({'failed': repr(ex)}); D.log('FAILED %r' % ex)
finally:
    R.release(ticket)
rows.append({'run_unchanged': before == R.listing(RUN)})
(work / 'result.json').write_text(json.dumps(rows, indent=1), encoding='utf-8')
