"""Every line of a trial's history spoilt in turn, whole in the second copy: is each file byte for byte as before? putback.py <run folder>"""
from kit import *
src = Path(sys.argv[1]); OUT = R / 'tmp' / f'putback-{time.time_ns()}'; OUT.mkdir(); ST = OUT / 'st'; bad = []
whole = (src / 'result.strehl-history.jsonl').read_bytes(); L = whole.split(b'\n')[:-1]
for n in range(1, len(L), int((sys.argv[2:] or [1])[0])):
    d = OUT / str(n); d.mkdir()
    for p in src.glob('result.*'):
        if p.is_file() and p.suffix in ('.json', '.jsonl', '.tiff') and 'damaged' not in p.name: os.link(p, d / p.name) if p.suffix == '.tiff' else shutil.copy2(p, d / p.name)
    if (src / 'result.strehl-history').is_dir(): shutil.copytree(src / 'result.strehl-history', d / 'result.strehl-history')
    h = d / 'result.strehl-history.jsonl'; h.write_bytes(b'\n'.join(L[:n] + [L[n][:60]] + L[n+1:]) + b'\n'); g = model(HEAD, d / 'result.strehl-edits.json', ST, 'shut out', True); now = h.read_bytes()
    if not now.startswith(whole): N = now.split(b'\n')[:-1]; bad.append((n, g.get('shut_out') or g, [(i, a[:200], b[:200]) for i, (a, b) in enumerate(zip(L, N)) if a != b][:2]))
    if len(now) != len(whole): say(f'line {n}: more in the file', now[len(whole):][:300])
say('lines tried', len(range(1, len(L), int((sys.argv[2:] or [1])[0])))); say('not as before', len(bad)); [say('  ', b) for b in bad[:6]]
