import subprocess, sys, pathlib, re, os
T = pathlib.Path('G:/strehl-work/tb-review-finish/mut/repo/scripts')
M = [
 ('0 nothing broken', None, None, None),
 ('1 a fill looks for its own source', 'bench/remake.py', "(self.work / 'sources.json').write_text(json.dumps(pins), 'utf-8')", "(self.work / 'sources.json').write_text('{}', 'utf-8')"),
 ('2 another source is not compared', 'bench/remake.py', "if now is None or now['source'] != t['source']:", "if now is None:"),
 ('3 outline cut without asking', 'bench/remake.py', "for q in sorted(first['pieces'], key=lambda q: -q['px']):", "for q in []:"),
 ('4 the outline is asked about but not held', 'bench/rows.py', "np.save(work / job['file'], np.minimum(a, top))", "pass"),
 ('5 the guard at 6 GB', 'bench/remake.py', "'finish.toml', 'chosen/things.json', 2.5, 8., 6e9", "'finish.toml', 'chosen/things.json', 6., 8., 6e9"),
 ('6 the wait for memory is gone', 'bench/remake.py', "while pace.available() < MOST + SPARE:", "while False:"),
 ('7 a thing moved by 4 px is let through', 'bench/remake.py', "if max(map(abs, q['shift'])) > SHIFT or q['like'] < LIKE:", "if q['like'] < .5:"),
 ('8 without= is not in the record', 'bench/remake.py', "'by': S.author, 'without': without,", "'by': S.author,"),
 ('9 a gone hair is not asked about', 'bench/remake.py', "if not _near(things, was['x'], was['y']) and not self.keeping:", "if False:"),
 ('10 the px of the hold are not said', 'bench/remake.py', "f\"{got['px held']} px held to the chosen outline\"", "f\"held\""),
 ('11 marks of the merge are dropped', 'bench/remake.py', "'marks': marks, 'owed': owed,", "'marks': [], 'owed': owed,"),
 ('12 half a file may stay', 'bench/remake.py', "        for file in put:\n            file.unlink(missing_ok=True)\n", ""),
]
pick = sys.argv[1:]
for name, file, was, now in M:
    if pick and name.split()[0] not in pick: continue
    if file:
        p = T / file; text = p.read_bytes().decode('utf-8'); t = text.replace('\r\n', '\n'); assert t.count(was) == 1, (name, t.count(was)); p.write_text(t.replace(was, now), 'utf-8', newline='\n')
    try:
        r = subprocess.run([sys.executable, '-B', str(T / 'test-bench-remake.py')], capture_output=True, text=True, encoding='utf-8', errors='replace')
    finally:
        if file: p.write_bytes(text.encode('utf-8'))
    print(name, '->', (r.stderr.strip().splitlines() or ['?'])[-1], sorted(set(re.findall(r'^(?:FAIL|ERROR): (\w+)', r.stderr, re.M))), flush=True)
