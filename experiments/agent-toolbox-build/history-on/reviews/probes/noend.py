"""A damaged line in a history whose last line has no line end: does the shutting out glue its new step to that line?"""
exec(open(r'G:\strehl-work\tb-review-history-on\probes\damage.py').read().split("C = sys.argv[2:]")[0])
for k in ('no line end', 'a line end'):
    d, e, h, s = base('n' + k[0]); L = W(h); s2 = json.loads(e.read_text('utf-8')); s2['global']['whites'] = 9.; e.write_text(json.dumps(s2)); t = L[:]; t[3] = t[3][:50]
    see(k, d, e, h, None, b'\n'.join(t) + (b'\n' if k[0] == 'a' else b'')); say('  every line reads', all(json.loads(l) for l in W(h)))
