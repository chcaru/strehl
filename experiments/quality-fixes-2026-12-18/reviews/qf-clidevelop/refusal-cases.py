"""Delta review of qf-clidevelop (fb8c0703b): when does `develop --recipe` refuse to leave side files out?

    python -I refusal-cases.py <strehl.exe> <scratch dir> <a valid edits file to copy> <out.json>

Each case builds a fresh folder with `result.strehl-edits.json` (a copy of a valid edits file) and the side
files the case names, and points the command at a master that does not exist. "refused" means the command
stopped with the side-file message before reading anything else; "load" means it went on to the master
(so it would have developed). No picture is developed.
"""
import json
import pathlib
import shutil
import subprocess
import sys

exe, root, edits_src, out = sys.argv[1], pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3]), sys.argv[4]
DOTS, RELIEF = 'result.strehl-ground-spots.json', 'result.strehl-relief.json'
GOOD_RELIEF = json.dumps({'format': 1, 'relief': 0.5})


def case(name, files, extra, recipe_name='result.strehl-edits.json', cwd_relative=False, with_recipe=True):
    d = root / name.replace(' ', '-').replace('/', '-')
    if d.exists():
        shutil.rmtree(d)
    d.mkdir(parents=True)
    shutil.copyfile(edits_src, d / recipe_name)
    for fname, text in files.items():
        (d / fname).write_text(text, encoding='utf-8')
    recipe = recipe_name if cwd_relative else str(d / recipe_name)
    # The recipe and output first, the input last: the option order the lane's own tests do not use.
    args = [exe, 'develop', '--out', str(d / 'x.png')]
    if with_recipe:
        args += ['--recipe', recipe]
    args += [str(d / 'no-such-master.tiff')]
    r = subprocess.run(args + extra, capture_output=True, text=True, cwd=d, timeout=60)
    err = r.stderr
    kind = ('refused' if 'beside its edits that Develop applies' in err else
            'load' if 'no-such-master' in err or 'cannot find the file' in err else
            'parser' if r.returncode == 2 else 'other')
    tail = [x for x in err.strip().splitlines() if x.strip()][-1:]
    assert not (d / 'x.png').exists()
    return {'exit': r.returncode, 'result': kind, 'stderr_tail': tail}


cases = {
    'nothing beside': ({}, []),
    'dots only': ({DOTS: '{}'}, []),
    'Relief only': ({RELIEF: GOOD_RELIEF}, []),
    'both': ({DOTS: '{}', RELIEF: GOOD_RELIEF}, []),
    'dots file empty (0 bytes)': ({DOTS: ''}, []),
    'Relief file unreadable': ({RELIEF: 'garbage'}, []),
    'Relief only, --relief 1': ({RELIEF: GOOD_RELIEF}, ['--relief', '1']),
    'Relief only, --relief 0': ({RELIEF: GOOD_RELIEF}, ['--relief', '0']),
    'dots only, --relief 1': ({DOTS: '{}'}, ['--relief', '1']),
    'both, --without-side-files': ({DOTS: '{}', RELIEF: GOOD_RELIEF}, ['--without-side-files']),
    'both, --side-files, files unreadable': ({DOTS: 'x', RELIEF: 'y'}, ['--side-files']),
    'both, --side-files and --without-side-files': ({DOTS: '{}'}, ['--side-files', '--without-side-files']),
    'both, preset mode': ({DOTS: '{}', RELIEF: GOOD_RELIEF},
                          ['--export-presets', str(root.parent / 'settings-copy' / 'export-presets.json'),
                           '--preset', 'Web']),
}
rows = {}
for name, (files, extra) in cases.items():
    rows[name] = case(name, files, extra)
# The recipe passed by a relative path from its own folder.
rows['dots only, relative --recipe'] = case('rel', {DOTS: '{}'}, [], cwd_relative=True)
# The recipe copied under another name beside the original's side files: the check cannot see them.
rows['dots beside, recipe copied as edits-copy.json'] = case('copy', {DOTS: '{}'}, [],
                                                             recipe_name='edits-copy.json')
# No --recipe at all, side files beside the master: no edits are used, nothing is compared.
rows['no --recipe, dots beside the master'] = case('norecipe', {DOTS: '{}'}, [], with_recipe=False)
for k, v in rows.items():
    print('%-48s exit %d  %-8s %s' % (k, v['exit'], v['result'], (v['stderr_tail'] or [''])[0][:110]))
pathlib.Path(out).write_text(json.dumps(rows, indent=1), encoding='utf-8')
