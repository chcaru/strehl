"""ONE whole render on the processor by a chosen picture's recipe, with or without the form. ONLY ON THE ROOT'S WRITTEN WORD.
    python -B whole.py <strehl program> <beetle|scarab> <unset|form>          one render
    python -B whole.py <strehl program> --check                              the recipes and the room only; no shot is read
`form` is the recipe with one word more, `pits = "two-reads"`; the file is made here and kept beside the master. Everything else is the shared driver's: ticket, lock, 27 GB of
free memory, stop under 10 GB, the capture read only, a private copy of the placement map, a fresh cache. Mine: 40 GB of commit room asked for before the ticket is taken,
the processor's fold, a limit of 60 minutes for its 15. Out: G:/strehl-work/qf-pitfit/whole/renders/<label>/. BENCH_HOME holds stacks.json, never committed."""
import os
import pathlib
import subprocess
import sys
import tempfile
import tomllib

HERE = pathlib.Path(__file__).resolve()
G = pathlib.Path('G:/strehl-work/qf-pitfit')
os.environ['BENCH_HOME'] = str(G / 'whole')
os.environ['BENCH_LANE'] = 'qf-pitfit'
os.environ['TEMP'] = os.environ['TMP'] = str(G / 'tmp')
sys.path.insert(0, str(HERE.parents[3] / 'scripts'))
from bench import render      # noqa: E402

render.LIMIT_S = 60 * 60
render.MACHINE['STREHL_GPU_FOLD'] = 'off'
ROOM = 40
LABEL = {'beetle': 'black-jewel-beetle', 'scarab': 'green-scarab'}


def commit_room():
    say = '[math]::Floor((Get-CimInstance Win32_OperatingSystem).FreeVirtualMemory / 1MB)'
    return int(subprocess.run(['powershell', '-NoProfile', '-Command', say], capture_output=True, text=True, check=True).stdout)


def recipe(which, arm):
    """The chosen picture's recipe, or a copy of it with the form."""
    old = HERE.parents[2] / 'agent-toolbox-3/recipe' / (LABEL[which] + '.recipe.toml')
    if arm == 'unset':
        return old
    text = old.read_text('utf-8')
    assert text.count('\n[merge.why]\n') == 1 and 'pits' not in tomllib.loads(text)['merge']
    text = text.replace('\n[merge.why]\n', '\n[merge.why]\npits = { reason = "flat floors of dark pits beside glints; a render to look at the form, not a chosen picture", at = [%s] }\n'
                        % {'beetle': '[4328, 3143]', 'scarab': '[4190, 5240]'}[which])
    head, tail = text.split('\n[merge]\n')
    new = G / 'whole' / ('%s-form.recipe.toml' % LABEL[which])
    new.write_text(head + '\n[merge]\npits = "two-reads"\n' + tail, 'utf-8', newline='\n')
    return new


def check(program, which, arm):
    label, folder, mapped = render.find(LABEL[which])
    asked = recipe(which, arm)
    wants = tomllib.loads(asked.read_text('utf-8'))
    with tempfile.TemporaryDirectory(dir=G / 'tmp') as d:
        env = render.clean() | render.MACHINE | {'STREHL_CACHE_DIR': d, 'STREHL_WARPMAP': mapped}
        line = [program, 'stack', folder, *wants['engine']['arguments'], '--recipe', asked, '--out', d + '/p.tiff', '--linear-master', d + '/m.tiff', '--recipe-check']
        done = subprocess.run([str(c) for c in line], env=env, capture_output=True)
    same = render.sha(mapped) == wants['stack']['placement']
    print(which, arm, 'recipe accepted' if done.returncode == 0 else 'REFUSED: ' + done.stderr.decode('utf-8', 'replace').replace(str(folder), '<stack>'), '| its placement map' if same else '| ANOTHER PLACEMENT MAP')
    return done.returncode == 0 and same


program, *what = sys.argv[1:]
room = commit_room()
print('commit room %d GB (%d asked for), free memory %.1f GB' % (room, ROOM, render.available()))
if what == ['--check']:
    sys.exit(0 if all([check(program, w, a) for w in LABEL for a in ('unset', 'form')]) else 1)
which, arm = what
assert which in LABEL and arm in ('unset', 'form')
if room < ROOM:
    sys.exit('under %d GB of commit room: not started' % ROOM)
if not check(program, which, arm):
    sys.exit('not started')
seen = render.fold(LABEL[which], recipe=recipe(which, arm), program=program, keep_picture=True)
print({k: seen.get(k) for k in ('folder', 'master', 'exit', 'stopped', 'peak_private_gb', 'peak_working_set_gb', 'lowest_free_gb', 'seconds_not_a_timing', 'host_load_percent')})
sys.exit(0 if seen['master'] else 1)
