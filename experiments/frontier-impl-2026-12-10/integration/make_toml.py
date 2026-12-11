"""Write crates/strehl-core/profiles/ilce-7cr.toml from the two JSON profiles (p6's body profile in strehl-core,
c1's exposure profile in strehl-ui), adding the filled rows' variance by ISO (review of p6, finding 3), and check
that the TOML reads back to exactly the JSON's values (tomllib).

    python -I make_toml.py <repo root>
"""
import json
import pathlib
import sys
import tomllib

root = pathlib.Path(sys.argv[1])
core = json.loads((root / 'crates/strehl-core/profiles/ilce-7cr.json').read_text(encoding='utf-8'))
ui = json.loads((root / 'crates/strehl-ui/profiles/ilce-7cr.json').read_text(encoding='utf-8'))
assert core['model'] == ui['model'] == 'ILCE-7CR'

BY_ISO = [{
    'from_iso': 400,
    'variance_factor': 0.537,
    'source': ("review of lane p6 (experiments/frontier-impl-2026-12-10/reviews/p6.md, finding 3): the filled rows' "
               "variance over level against their neighbours, four-shot flats of 2026-12-10, member pairs: 0.541 at "
               "ISO 400, 0.534 at ISO 1600, 0.535 at ISO 6400 (0.574 at ISO 100 on the same flats); 0.537 is the mean "
               "of the three from ISO 400, where the body's second conversion gain starts. The read factor is not "
               "measured apart there (the high-ISO frames do not support 0.79): it is taken equal to the photon "
               "factor"),
}]


def val(v):
    if isinstance(v, bool):
        return 'true' if v else 'false'
    if isinstance(v, str):
        return json.dumps(v, ensure_ascii=False)
    if isinstance(v, int):
        return str(v)
    if isinstance(v, float):
        return repr(v)
    if isinstance(v, list):
        if all(isinstance(x, int) for x in v) and len(v) > 12:
            lines, line = [], []
            for x in v:
                line.append(str(x))
                if len(line) == 16:
                    lines.append('  ' + ', '.join(line) + ',')
                    line = []
            if line:
                lines.append('  ' + ', '.join(line) + ',')
            return '[\n' + '\n'.join(lines) + '\n]'
        return '[' + ', '.join(val(x) for x in v) + ']'
    raise TypeError(type(v))


def table(name, d, out):
    scalars = {k: v for k, v in d.items() if not isinstance(v, dict) and not (isinstance(v, list) and v and isinstance(v[0], dict))}
    subs = {k: v for k, v in d.items() if isinstance(v, dict)}
    arrays = {k: v for k, v in d.items() if isinstance(v, list) and v and isinstance(v[0], dict)}
    if name:
        out.append('\n[%s]' % name)
    for k, v in scalars.items():
        out.append('%s = %s' % (k, val(v)))
    for k, v in arrays.items():
        for item in v:
            out.append('\n[[%s.%s]]' % (name, k) if name else '\n[[%s]]' % k)
            for kk, vv in item.items():
                out.append('%s = %s' % (kk, val(vv)))
    for k, v in subs.items():
        table('%s.%s' % (name, k) if name else k, v, out)


fs = dict(core['filled_sites'])
fs_scalars = {k: v for k, v in fs.items() if not isinstance(v, dict)}
fs_tables = {k: v for k, v in fs.items() if isinstance(v, dict)}
filled = dict(fs_scalars)
filled['by_iso'] = BY_ISO
filled.update(fs_tables)
doc = {'model': core['model'], 'filled_sites': filled, 'exposure': ui['exposure']}

out = [
    '# The ILCE-7CR\'s data profile: what is true of this camera body, measured. One file per camera',
    '# model, read by strehl_core::profile for the engine and the desktop (SYNTHESIS section 4.1: camera',
    '# profiles are a TOML table). Merged in integration round 2 from p6\'s filled_sites (strehl-core) and',
    '# c1\'s exposure (strehl-ui), values unchanged; filled_sites.by_iso added from the review of p6.',
]
table('', {'model': doc['model']}, out)
table('filled_sites', doc['filled_sites'], out)
table('exposure', doc['exposure'], out)
text = '\n'.join(out) + '\n'
dest = root / 'crates/strehl-core/profiles/ilce-7cr.toml'
dest.write_text(text, encoding='utf-8', newline='\n')

back = tomllib.loads(text)
want = {'model': core['model'], 'filled_sites': dict(core['filled_sites'], by_iso=BY_ISO), 'exposure': ui['exposure']}
assert back == want, 'TOML does not read back to the JSON values'
print('wrote', dest, len(text), 'bytes; reads back equal to the JSON values plus by_iso')
