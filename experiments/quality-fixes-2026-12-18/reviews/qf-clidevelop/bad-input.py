"""Review of qf-clidevelop: what `strehl develop` does with bad input to the new options.

    python -I bad-input.py <strehl.exe> <scratch dir> <export-presets.json copy> <out.json>

Every case points at a master that does not exist, so a case whose own error is not raised reaches the
master's load and fails there instead ("load" in the table): no picture is developed. Writes the presets
variants into the scratch dir. Records the exit code and the last line of stderr per case.
"""
import copy
import json
import pathlib
import subprocess
import sys

exe, scratch, presets_path, out = sys.argv[1], pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3]), sys.argv[4]
scratch.mkdir(parents=True, exist_ok=True)
base = json.loads(presets_path.read_text(encoding='utf-8'))
missing_master = str(scratch / 'no-such-master.tiff')
recipe = str(scratch / 'no-such-edits.json')


def variant(name, edit):
    d = copy.deepcopy(base)
    edit(d)
    p = scratch / ('presets-%s.json' % name)
    p.write_text(json.dumps(d, indent=1), encoding='utf-8')
    return str(p)


def web(d):
    return next(p for p in d['presets'] if p['name'] == 'Web')


cases = {
    'missing preset name': ['--export-presets', str(presets_path), '--preset', 'NoSuch', '--out', 'x.avif'],
    'preset name in other case': ['--export-presets', str(presets_path), '--preset', 'web', '--out', 'x.avif'],
    'archive preset': ['--export-presets', str(presets_path), '--preset', 'Archive', '--out', 'x.avif'],
    'preset format against extension': ['--export-presets', str(presets_path), '--preset', 'Web', '--out',
                                        'x.png'],
    'unknown field in settings': ['--export-presets',
                                  variant('unknown-settings', lambda d: web(d)['output']['settings'].update(
                                      {'dither': True})), '--preset', 'Web', '--out', 'x.avif'],
    'unknown field in output': ['--export-presets',
                                variant('unknown-output', lambda d: web(d)['output'].update({'look': 1})),
                                '--preset', 'Web', '--out', 'x.avif'],
    'unknown field at preset level (ignored by design?)': [
        '--export-presets', variant('unknown-preset', lambda d: web(d).update({'colour': 'red'})), '--preset',
        'Web', '--out', 'x.avif'],
    'two presets of one name': ['--export-presets',
                                variant('dup', lambda d: d['presets'].append(copy.deepcopy(web(d)))),
                                '--preset', 'Web', '--out', 'x.avif'],
    'metadata text inside a preset': ['--export-presets',
                                      variant('text', lambda d: web(d)['output']['settings'].update(
                                          {'metadata': {'artist': 'someone'}})), '--preset', 'Web', '--out',
                                      'x.avif'],
    'gain_map true in a hand-edited preset (desktop overrides it from its marks)': [
        '--export-presets', variant('gainmap', lambda d: web(d)['output']['settings'].update({'gain_map': True})),
        '--preset', 'Web', '--out', 'x.avif'],
    'presets file is not JSON': ['--export-presets', str(scratch / 'not-json.json'), '--preset', 'Web', '--out',
                                 'x.avif'],
    'presets file missing': ['--export-presets', str(scratch / 'absent.json'), '--preset', 'Web', '--out',
                             'x.avif'],
    '--preset without --export-presets': ['--preset', 'Web', '--out', 'x.avif'],
    '--export-presets with --hdr': ['--export-presets', str(presets_path), '--preset', 'Web', '--hdr', '--out',
                                    'x.avif'],
    '--export-presets with --speed': ['--export-presets', str(presets_path), '--preset', 'Web', '--speed', '10',
                                      '--out', 'x.avif'],
    '--resize-filter without a resize': ['--resize-filter', 'lanczos3', '--out', 'x.png'],
    '--sharpen-amount 5 (out of range)': ['--sharpen-amount', '5', '--out', 'x.png'],
    '--long-edge 8 (out of range)': ['--long-edge', '8', '--out', 'x.png'],
    '--date-time malformed': ['--date-time', '2026-13-45T25:61:61', '--out', 'x.png'],
    '--date-time not a date': ['--date-time', 'yesterday', '--out', 'x.png'],
    '--utc-offset-minutes without --date-time': ['--utc-offset-minutes', '60', '--out', 'x.png'],
    '--relief with --side-files': ['--recipe', recipe, '--side-files', '--relief', '1', '--out', 'x.png'],
    '--side-files without --recipe': ['--side-files', '--out', 'x.png'],
    '--ground-largest-only without --seed-ground-key': ['--ground-largest-only', '--out', 'x.png'],
    'scale bar preset without --um-per-px': ['--export-presets',
                                             variant('bar', lambda d: web(d)['output']['settings'].update(
                                                 {'scale_bar': True})), '--preset', 'Web', '--out', 'x.avif'],
}
(scratch / 'not-json.json').write_text('{ not json', encoding='utf-8')
rows = {}
for name, args in cases.items():
    args = [a if a not in ('x.avif', 'x.png') else str(scratch / a) for a in args]
    r = subprocess.run([exe, 'develop', missing_master, *args], capture_output=True, text=True, timeout=120)
    tail = [line for line in r.stderr.strip().splitlines() if line.strip()][-3:]
    reached_load = 'no-such-master' in r.stderr
    rows[name] = {'exit': r.returncode, 'reached_the_master_load': reached_load, 'stderr_tail': tail}
    print('%-75s exit %d %s | %s' % (name, r.returncode, 'LOAD' if reached_load else 'own error',
                                     tail[-1][:150] if tail else ''))
    for leftover in ('x.avif', 'x.png'):
        assert not (scratch / leftover).exists(), 'an output was written'
pathlib.Path(out).write_text(json.dumps(rows, indent=1), encoding='utf-8')
