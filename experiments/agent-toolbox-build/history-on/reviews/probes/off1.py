"""Off is main, on my own commands: an 'old' photograph made by main's desktop, then the same work by main's program and by the
head's, setting off. Settings after each command, the whole snapshot, every file beside, every export."""
from kit import *
import memguard
OUT = R / 'tmp' / f'off1-{time.time_ns()}'; OUT.mkdir()
SHELL = {'id': 'shell', 'label': 'the shell', 'kind': 'other', 'region': {'kind': 'ellipse', 'center': [0.5, 0.5], 'radius': [0.2, 0.2]}}
LEG = {'id': 'leg', 'label': 'a leg', 'kind': 'other', 'region': {'kind': 'ellipse', 'center': [0.7, 0.4], 'radius': [0.06, 0.1]}}
def heal(x, y): return {'center': [x, y], 'radius': [.012, .015], 'source_offset': [.05, .02], 'enabled': True}
def old_photo():
    run = made(OUT / 'old/run')
    (OUT / 'old/state').mkdir()
    with Desk(MAIN, run, OUT / 'old/state') as d:
        for op, f in (('set_adjustments', {'adjustments': {'exposure': .4, 'contrast': 9.}}), ('annotate', {'annotation': SHELL}), ('annotate', {'annotation': LEG}),
                      ('set_adjustments', {'adjustments': {'exposure': .7}, 'region_id': 'shell'}), ('set_relief', {'strength': .8}), ('set_key_area', {'region_id': 'leg', 'choice': 'keep'}),
                      ('save_edit_version', {'name': 'old one'})):
            g = d.do(op, **f); say('  old:', f'{op} {g.get("error") or "ok"}')
        rec = d.snap()['development']; rec = {k: v for k, v in rec.items()}
        rec['heals'] = [heal(.4, .45), heal(.62, .5)]
        g = d.do('set_develop', recipe=rec); say('  old: heals', g.get('error') or 'ok')
        time.sleep(2)
    return run
VOL = re.compile(r'"(?:revision|pid|elapsed[^"]*|created[^"]*|[^"]*_ms|time[^"]*|modified[^"]*|id|build)": (?:"[^"]*"|[\d.]+|null)')
def plain(o, root):
    t = json.dumps(o, sort_keys=True).replace(json.dumps(str(root))[1:-1], 'ROOT')
    return VOL.sub('"V"', t)
def leaves(o, at=''):
    if isinstance(o, dict):
        for k, v in o.items(): yield from leaves(v, f'{at}/{k}')
    elif isinstance(o, list):
        for i, v in enumerate(o): yield from leaves(v, f'{at}/{i}')
    else: yield at, o
def work(exe, src, name):
    root = OUT / name; shutil.copytree(src, root / 'run'); (root / 'state').mkdir()
    # a foreign history beside it: neither may read or touch it
    foreign = root / 'run/result.strehl-history.jsonl'; foreign.write_bytes(b'{"n":0,"do":"begin","half a li'); 
    said, files = [], {}
    def look(d, op, g):
        s = d.snap(); said.append((op, (g.get('error') or '').replace(str(root), 'ROOT'), s))
    with Desk(exe, root / 'run', root / 'state') as d:
        look(d, 'opened', {})
        for op, f in (('undo', {}), ('redo', {}), ('set_relief', {'strength': .8}), ('set_relief', {'strength': .35}), ('undo', {}), ('redo', {}), ('undo', {}),
                      ('clear_ground_spot', {'at': [.05, .05]}), ('set_adjustments', {'adjustments': {'highlights': -15., 'clarity': 12.}}),
                      ('annotate', {'annotation': SHELL | {'id': 'two', 'label': 'two'}}), ('set_adjustments', {'adjustments': {'saturation': 9.}, 'region_id': 'two'}),
                      ('set_key_area', {'region_id': 'leg', 'choice': 'black'}), ('set_plate', {'frame': {'center': [450, 300], 'size': [700, 500], 'turn_deg': 7.}}),
                      ('undo', {}), ('undo', {}), ('undo', {}), ('redo', {}), ('redo', {}), ('switch_step', {'step': 1, 'on': False}),
                      ('save_edit_version', {'name': 'mine'}), ('set_relief', {'strength': 0.}), ('undo', {}), ('remove_annotation', {'id': 'two'}),
                      ('set_adjustments', {'adjustments': {'temperature': 500., 'nosuch': 3.}}), ('set_relief', {'strength': 3.}), ('adaptive_develop', {'strength': .5})):
            look(d, op, d.do(op, **f)); 
        time.sleep(3)
        look(d, 'after', {})
        for n, fmt, k in (('a', 'png', {}), ('b', 'tiff', {}), ('c', 'jpeg', {}), ('d', 'avif', {'hdr': False}), ('e', 'avif', {'hdr': True}), ('f', 'avif', {'hdr': True, 'gain_map': True}), ('g', 'tiff', {'color_space': 'display_p3'})):
            f = d.export('mine-' + n, fmt, **k); files['export ' + n] = f if isinstance(f, str) else sha(f)
        g = d.do('export_ticked_presets'); end = time.time() + 200
        while time.time() < end and (s := d.snap()['export_capabilities']['station'])['running'] or not (s['result'] or s['error']) and time.time() < end: time.sleep(1)
        look(d, 'presets', g)
    with Desk(exe, root / 'run', root / 'state') as d:
        look(d, 'opened again', {}); look(d, 'undo', d.do('undo'))
        g = d.do('preview', target={'kind': 'final'}, max_side=700)
        files['preview'] = hashlib.sha256(json.dumps((g.get('data') or {}).get('result', g).get('image') if isinstance(g.get('data'), dict) else g).encode()).hexdigest()[:16]
        say(name + ' preview', str(g)[:120])
        look(d, 'end', d.do('set_adjustments', adjustments={'exposure': -.1})); time.sleep(2)
    for base in (root / 'run', root / 'state/library', root / 'state'):
        for p in sorted(base.rglob('*')):
            if p.is_file() and not any(x in p.parts for x in ('cache', 'tmp', 'local', 'roaming')) and not p.name.startswith(('session', 'request')):
                t = p.read_bytes()
                files[str(p.relative_to(root))] = hashlib.sha256(t.replace(json.dumps(str(root))[1:-1].encode(), b'ROOT')).hexdigest()[:16]
    say(name + ': the foreign history is untouched', foreign.read_bytes() == b'{"n":0,"do":"begin","half a li')
    return said, files, root
src = old_photo()
say('old files', sorted(p.name for p in src.iterdir()))
a, b = work(MAIN, src, 'main'), work(HEAD, src, 'head')
dif = 0
for (op, e1, s1), (_, e2, s2) in zip(a[0], b[0]):
    dev = s1['development'] == s2['development']; full = plain(s1, a[2]) == plain(s2, b[2])
    if not dev or e1 != e2 or not full:
        dif += 1; say(f'DIFFERS {op}', f'development {dev}, error {e1 == e2}')
        l1, l2 = dict(leaves(json.loads(json.dumps(s1).replace(json.dumps(str(a[2]))[1:-1], 'ROOT')))), dict(leaves(json.loads(json.dumps(s2).replace(json.dumps(str(b[2]))[1:-1], 'ROOT'))))
        for k in sorted(l1.keys() | l2.keys()):
            if l1.get(k, '-') != l2.get(k, '-'): say('   ', f'{k}: {str(l1.get(k, "-"))[:80]} | {str(l2.get(k, "-"))[:80]}')
say('commands compared', f'{len(a[0])}, that differ {dif}; refused {[(o, e[:60]) for o, e, _ in b[0] if e]}')
norm = lambda f: {re.sub(r'\d{10,}|[0-9a-f]{32,}|[0-9a-f-]{36}', '#', k): v for k, v in f.items()}
f1, f2 = norm(a[1]), norm(b[1])
for k in sorted(f1.keys() | f2.keys()):
    say('same   ' if f1.get(k) == f2.get(k) else 'DIFFERS', f'{k} {f1.get(k)} {f2.get(k)}')
