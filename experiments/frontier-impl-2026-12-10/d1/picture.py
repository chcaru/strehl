"""Lane d1: every comparison for one picture, once its renders exist.

  python picture.py <tag> [desk] [engine]

desk: the desktop's outputs of out/<tag>/base/master.tiff with the baseline and the fixed build (strehl-edit's
ground-key-review example: key-on.tiff = the default SDR export, key-off.tiff = the same without the ground key;
the d1_census harness: hdr-keyon.f32, sdr-identity-keyoff.f32, keyed.u8, harness.json), compared by compare.py;
the large files are deleted afterwards. engine: the engine photographs out/<tag>/{base,fix}/result.tiff and
out/<tag>/{base,fix}-kneeoff/result.tiff (and the fixed render's master against the baseline's, by SHA-256).
Appends JSON lines to C:/strehl-scratch/impl/d1/results/<tag>.jsonl.
"""
import json
import os
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path('C:/strehl-scratch/impl/d1')
HERE = pathlib.Path(__file__).resolve().parent
tag = sys.argv[1]
what = set(sys.argv[2:]) or {'desk', 'engine'}
out = ROOT / 'out' / tag
master = out / 'base' / 'master.tiff'
res = ROOT / 'results'
res.mkdir(exist_ok=True)
log = open(res / (tag + '.jsonl'), 'a', encoding='utf-8')


def compare(label, a, b, *extra):
    p = subprocess.run([sys.executable, str(HERE / 'compare.py'), label, str(master), str(a), str(b), *extra],
                       capture_output=True, text=True)
    line = p.stdout.strip() or json.dumps({'label': label, 'error': p.stderr[-2000:], 'exit': p.returncode})
    log.write(line + '\n')
    log.flush()
    print(line[:400], flush=True)


def knee_line(p):
    if not p.exists():
        return None
    m = re.search(r'gamut\s+: (.*)', p.read_text(errors='replace'))
    return m.group(1)[:120] if m else None


if 'desk' in what and not (out / 'desk.done').exists():
    for build in ('base', 'fix'):
        d = out / (build + '-desk')
        d.mkdir(exist_ok=True)
        if not (d / 'key-off.tiff').exists():
            with open(d / 'gk.log', 'w') as f:
                rc = subprocess.run([str(ROOT / ('bin-' + build) / 'ground-key-review.exe'), str(master), str(d)],
                                    stdout=f, stderr=subprocess.STDOUT).returncode
            log.write(json.dumps({'label': build + ' ground-key-review', 'exit': rc}) + '\n')
        if not (d / 'key-off.tiff').exists():
            # No ground key measurable (the PLA scenes): the desktop's default export as census.md section 1
            # made it, `strehl develop master.tiff --out dev.tiff`.
            with open(d / 'develop.log', 'w') as f:
                rc = subprocess.run([str(ROOT / ('bin-' + build) / 'strehl.exe'), 'develop', str(master), '--out',
                                     str(d / 'key-off.tiff')], stdout=f, stderr=subprocess.STDOUT).returncode
            log.write(json.dumps({'label': build + ' strehl develop (no key)', 'exit': rc}) + '\n')
        if not (d / 'hdr-keyon.f32').exists():
            env = dict(os.environ, STREHL_D1_MASTER=str(master), STREHL_D1_OUT=str(d))
            with open(d / 'harness.log', 'w') as f:
                rc = subprocess.run([str(ROOT / ('bin-' + build) / 'edit-tests.exe'), 'd1_census', '--ignored',
                                     '--nocapture'], stdout=f, stderr=subprocess.STDOUT, env=env).returncode
            h = json.loads((d / 'harness.json').read_text()) if rc == 0 else {}
            log.write(json.dumps({'label': build + ' harness', 'exit': rc, **h}) + '\n')
    b, f = out / 'base-desk', out / 'fix-desk'
    keyed = ['keyed=' + str(b / 'keyed.u8')] if (b / 'keyed.u8').exists() else []
    on = 'key-on.tiff' if (b / 'key-on.tiff').exists() else None
    if on:
        compare('desk sdr key-on', b / on, f / on, *keyed)
    compare('desk sdr key-off', b / 'key-off.tiff', f / 'key-off.tiff',
            *(['ground=' + str(b / on)] if on else []))
    compare('desk hdr (key-on when keyed)', b / 'hdr-keyon.f32', f / 'hdr-keyon.f32', *keyed)
    compare('desk sdr knee identity key-off', b / 'sdr-identity-keyoff.f32', f / 'sdr-identity-keyoff.f32')
    for d in (b, f):
        for name in ('key-on.tiff', 'key-off.tiff', 'hdr-keyon.f32', 'sdr-identity-keyoff.f32', 'keyed.u8'):
            (d / name).unlink(missing_ok=True)
    (out / 'desk.done').write_text('done\n')

if 'engine' in what:
    shas = {}
    for arm in ('base', 'fix', 'base-kneeoff', 'fix-kneeoff'):
        s = out / arm / 'sha256.txt'
        shas[arm] = s.read_text().strip().splitlines() if s.exists() else None
    log.write(json.dumps({'label': 'engine renders', 'sha256': shas,
                          'knee': {a: knee_line(out / a / 'log.txt') for a in shas}}) + '\n')
    compare('engine result.tiff', out / 'base' / 'result.tiff', out / 'fix' / 'result.tiff')
    compare('engine result.tiff knee off', out / 'base-kneeoff' / 'result.tiff',
            out / 'fix-kneeoff' / 'result.tiff')
log.close()
