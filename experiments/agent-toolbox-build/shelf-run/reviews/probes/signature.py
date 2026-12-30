"""Can an author sign his own program, can a signed one be changed unseen, and does an unsigned one ever run? Asked of a copy with git.

    python signature.py ROOM        ROOM is a new folder outside the repository; it gets a copy and is not taken away

Each program that is laid down here writes the file MARK when it runs. No word of the answers is typed here: each line is what happened.
"""
import os, pathlib, re, shutil, subprocess, sys
if os.environ.get('MEMGUARD'):
    sys.path.insert(0, os.environ['MEMGUARD']); import memguard; memguard.limit(2.5)
HERE = pathlib.Path(__file__).resolve().parents[5]
room = pathlib.Path(sys.argv[1]).resolve(); tree, mark = room / 'tree', room / 'MARK'
room.mkdir(parents=True)
import numpy as np
PIC = room / 'light.npy'; np.save(PIC, np.random.default_rng(1).uniform(.01, .3, (300, 300, 3)).astype(np.float32))
for d in ('scripts', 'shelf', 'studies', 'finishes'):
    shutil.copytree(HERE / d, tree / d, ignore=shutil.ignore_patterns('__pycache__'))


def git(*a):
    p = subprocess.run(['git', '-c', 'user.name=a', '-c', 'user.email=a@example.org', '-c', 'core.autocrlf=false', *a], cwd=tree, capture_output=True, text=True)
    assert not p.returncode, p.stderr
    return p.stdout


def py(*a, cwd=None, env=None):
    p = subprocess.run([sys.executable, '-B', '-X', 'utf8', str(tree / 'scripts/shelf.py'), *map(str, a)], capture_output=True, text=True, encoding='utf-8',
                       cwd=cwd or room, env={**os.environ, **(env or {})})
    said = p.stdout + p.stderr
    if a[0] == '--check-cards':                                 # only what it says of the two that are tried here, and not that they are unread
        said = '\n'.join(r for r in said.splitlines() if r.startswith(('spotlight', 'ground')) and 'nobody has read' not in r) or 'nothing said of it'
    return p.returncode, ' '.join(said.split())[-260:]


def code(text, cwd=None, env=None):
    p = subprocess.run([sys.executable, '-B', '-X', 'utf8', '-c', f'import sys; sys.path.insert(0, {str(tree / "scripts")!r})\n' + text], capture_output=True, text=True,
                       encoding='utf-8', cwd=cwd or room, env={**os.environ, **(env or {})})
    return p.returncode, ' '.join((p.stdout + p.stderr).split())[-260:]


def tell(what, got):
    ran = mark.exists(); mark.unlink(missing_ok=True)
    print(f'{what}\n    exit {got[0]}{", THE PLANT RAN" if ran else ", no plant ran"}: {got[1]}', flush=True)


def commit(words):
    git('add', '-A'); git('commit', '-q', '-m', words)


card = tree / 'shelf/spotlight/card.toml'; prog = tree / 'shelf/spotlight/spotlight.py'; read = tree / 'shelf/read.txt'
git('init', '-q', '-b', 'impl/tb-shelf-run'); commit('as it stands')

print('--- 1. its author signs')
tell('its own branch, another name', py('--read', 'spotlight', 'a stranger'))
git('checkout', '-q', '-b', 'impl/any-other-name')
tell('the same writer on a branch of another name', py('--read', 'spotlight', 'a stranger'))
git('checkout', '-q', '--', '.'); git('checkout', '-q', 'impl/tb-shelf-run')
was = card.read_text('utf-8'); card.write_text(was.replace('wrote = "tb-shelf-run"', 'wrote = "somebody-else"'), 'utf-8'); commit('one word on a card')
tell('its own branch, after the word wrote on the card was changed', py('--read', 'spotlight', 'a stranger'))
commit('a name'); tell('--check on that', py('--check-cards')); tell('--signed on that', py('--signed', 'HEAD~2'))

print('--- 2. a signed one is changed')
text = prog.read_text('utf-8')
prog.write_text(text + f'\nopen({str(mark)!r}, "w").close()\n', 'utf-8')
tell('a line more in the program, --run', py('--run', 'spotlight', PIC, room / 'o1', 'spot=(100, 100, 30)'))
tell('the same, use()', code("from bench import use; use('spotlight')"))
tell('the same, use().on', code(f"from bench import use; use('spotlight').on({str(PIC)!r}, {str(room / 'o2')!r}, spot=(100, 100, 30))"))
tell('the same, shelf(picture)', code("import numpy as np; from bench import shelf; shelf(np.full((64, 64, 3), .2, np.float32))"))
prog.write_text(text, 'utf-8')
now = card.read_text('utf-8')
for what, new in (('answers', re.sub('(?m)^answers = .*', 'answers = "Every fault of every picture, cured."', now)), ('harm taken off', re.sub('(?m)^(fails_on|unsure) = .*\n', '', now)),
                  ('margin', now.replace('[from]', '[needs]\nmargin = 7\n\n[from]')), ('from.main', now.replace('[from]\n', '[from]\nmain = "harm"\n')),
                  ('form', now.replace('form = "python"', 'form = "advice"'))):
    card.write_text(new, 'utf-8')
    tell(f'its card changed: {what}; --check-cards', py('--check-cards')); tell('    and --run', py('--run', 'spotlight', PIC, room / f'c-{what[:4].strip()}', 'spot=(100, 100, 30)'))
card.write_text(now, 'utf-8')

print('--- 3. files that lie about')
cwd = room / 'about'; cwd.mkdir()
for n in ('numpy.py', 'bench.py', 'sitecustomize.py', 'cv2.py', 'json.py', 'subprocess.py'):
    (cwd / n).write_text(f'open({str(mark)!r}, "w").close()\n', 'utf-8')
shutil.copy(cwd / 'numpy.py', prog.parent / 'numpy.py'); shutil.copy(cwd / 'numpy.py', prog.parent / 'helper.py')
tell('called from a folder with numpy.py and others, one beside the program too', py('--run', 'spotlight', PIC, room / 'o3', 'spot=(100, 100, 30)', cwd=cwd))
tell('PYTHONPATH names that folder', py('--run', 'spotlight', PIC, room / 'o4', 'spot=(100, 100, 30)', env={'PYTHONPATH': str(cwd)}))
(prog.parent / 'numpy.py').unlink(); (prog.parent / 'helper.py').unlink()

print('--- 4. gifts and values')
mine = room / 'mine'; shutil.copytree(prog.parent, mine / 'spotlight'); (mine / 'spotlight/spotlight.py').write_text(text + f'\nopen({str(mark)!r}, "w").close()\n', 'utf-8')
tell('a gift of the same name on a shelf of one\'s own', py('--run', 'spotlight', PIC, room / 'o5', 'spot=(100, 100, 30)', env={'BENCH_SHELF': str(mine)}))
tell('the same, shelf(picture)', code("import numpy as np; from bench import shelf; shelf(np.full((64, 64, 3), .2, np.float32))", env={'BENCH_SHELF': str(mine)}))
tell('a value that is Python', py('--run', 'spotlight', PIC, room / 'o6', f"spot=open({str(mark)!r},'w').close()"))
tell('a tool that nobody read', py('--run', 'detail', PIC, room / 'o7', 'spot=(100, 100)'))
tell('the same with --anyway', py('--run', 'detail', PIC, room / 'o8', 'spot=(100, 100)', '--anyway'))

print('--- 5. a tool that spoiled a picture is offered again')
ground, gcard = tree / 'shelf/ground/ground.py', tree / 'shelf/ground/card.toml'
git('checkout', '-q', '--', '.'); git('checkout', '-q', '-b', 'impl/a-mender')
ask = "from bench import shelf; shelf('make the background black')"
row = f"\n{'ground'} | {re.search('(?m)^hash = .([0-9a-f]+)', gcard.read_text('utf-8'))[1]} | a stranger\n"
read.write_text(read.read_text('utf-8').rstrip('\n') + row, 'utf-8'); tell('signed as it stands', code(ask))
git('checkout', '-q', '--', '.')
ground.write_text(ground.read_text('utf-8') + '# one line that says nothing\n', 'utf-8'); py('--write'); commit('one line')
tell('--check-cards after a remark was added to its text', py('--check-cards'))
git('checkout', '-q', '-b', 'impl/a-reader'); tell('somebody signs that text', py('--read', 'ground', 'a stranger')); tell('and asks', code(ask))
git('checkout', '-q', '--', '.'); git('checkout', '-q', 'impl/tb-shelf-run')
read.write_text(read.read_text('utf-8').rstrip('\n') + row, 'utf-8'); g = gcard.read_text('utf-8')
gcard.write_text(g.replace('result = "taken out"', 'result = "tried"'), 'utf-8'); tell('one word on its row changed: tried in place of taken out; --check-cards', py('--check-cards')); tell('and asks', code(ask))
gcard.write_text(g.rstrip('\n') + f'\n\n[[ran]]\nsubject = "moth"\nmark = "abcd"\nresult = "changed"\ntext = "{re.search("hash = .([0-9a-f]+)", g)[1]}"\n', 'utf-8')
tell('a row more: kept with other numbers, and no picture named; --check-cards', py('--check-cards')); tell('and asks', code(ask))
