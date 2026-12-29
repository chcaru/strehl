"""Round six. The switch OFF, where the first file has no whole line: main's program beside the head's. And ON, as a control."""
src = open(r'G:\strehl-work\tb-review-history-on\probes\offshut4.py', encoding='utf-8').read(); exec(src.split("for name, (a, b) in (")[0].split('"""', 2)[2])
half = L[0][:len(L[0]) // 2]
for what, first in (('half of line 0', half), ('a tiny piece', b'{"n":0,'), ('zeros', b'\0' * 500), ('blank lines', b'\n\n')):
    for two, second in (('none', None), ('the same', first), ('empty', b'')):
        for on in (False, True):
            r = []
            for exe in (MAIN, HEAD):
                N = globals().get('N', 0) + 1; d = OUT / f'q{N}'; d.mkdir(); e, h = d / 'p.strehl-edits.json', d / 'p.strehl-history.jsonl'; shutil.copy(d0 / 'p.tiff', d); shutil.copy(e0, e); h.write_bytes(first); second is not None and spare(h).write_bytes(second); (d / 'p.strehl-history').mkdir(); (d / 'p.strehl-history' / ('a' * 64)).write_bytes(b'pixels')
                o = [clean(model(exe, e, ST, c, on=on)) for c in ('report', 'settings')] + [clean(step(exe, e, ST, lambda s: s['global'].update(tint=77.), name='an agent', on=on)), clean(model(exe, e, ST, 'report', on=on))] + [(p.name, clean(p.read_bytes().decode('utf-8', 'replace')) if p.is_file() else '') for p in sorted(d.iterdir()) if 'history' in p.name]
                r.append(str(o).replace(f'q{N}', 'q'))
            say(f'{"on " if on else "off"} {what}, second {two}', 'same' if r[0] == r[1] else 'DIFFERENT')
