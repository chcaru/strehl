"""Plants in a copy of the bench: which does scripts/test-help.py catch?
Run: python plants.py <worktree> <scratch> [numbers]   (BENCH_PROGRAM named). PLANT_TEST names another test,
PLANT_ARGS its words: scripts/test-bench.py, or binds.py with 'scripts'."""
import os, pathlib, re, shutil, subprocess, sys
wt, work = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
I, H, M, P = '__init__.py', 'help.py', 'made.py', 'planned.py'
PLANTS = {
    'none (control)': [],
    # the design's own
    '1 argument renamed in the code alone': [(I, 'recipe=None, *, without=None', 'switches=None, *, without=None'), (I, "if recipe is None else []", "if switches is None else []"), (I, '(recipe or {})', '(switches or {})')],
    '2 public function without a page': [(I, "\nclass _Lazy:", "\ndef peep(folder):\n    return folder\n\n\nclass _Lazy:")],
    '3 attribute of the window renamed in the code alone': [(I, "self.worst = None", "self.gap = None"), (I, "w.worst = known['worst']\n    if not w.worst <= 1:\n        _aloud(f'this window is up to {w.worst:.1f}", "w.gap = known['worst']\n    if not w.gap <= 1:\n        _aloud(f'this window is up to {w.gap:.1f}")],
    '4 attribute that no example uses renamed (sure)': [(I, 'a.sure = [', 'a.surety = [')],
    # defaults
    '5 default size 800 to 400 in the code': [(I, 'at, size=800,', 'at, size=400,')],
    '6 default turn 1 to 0 in the code': [(I, 'turn=1, program=None):\n    """Opens', 'turn=0, program=None):\n    """Opens')],
    '7 fold on the processor by default': [(I, "on='card', filled_by", "on='processor', filled_by")],
    # lines deleted
    '8 page line deleted: Costs of fold': [(I, "    Costs: seconds, on the graphics card or on many cores. Nothing is kept.\n", "")],
    '9 page line deleted: an argument (turn)': [(I, "        turn (quarter turns to the left): stands the file upright. 1 for a camera on its side, 0 for one\n            held level.\n", "")],
    '10 half a page line deleted: "delete that"': [(I, " It keeps a folder in the store; delete\n        that, and the next call makes it again. It never asks.", "")],
    # false words
    '11 second line false: fold writes the picture': [(I, "Changes: nothing. It is a try: neither the window, the photograph nor any file is touched. It never asks.", "Changes: the photograph. It writes a new master over the old one, and asks first.")],
    '12 a promise nobody runs: a .why() on the window': [(I, ".where(i, j), .wide.\n", ".where(i, j), .wide, .why(x, y).\n")],
    '13 a stage that does not exist': [(I, "'noise': each plane's own noise.", "'noise': each plane's own noise. 'glints': the glint layer.")],
    '14 without=clamp said to be the gate': [(I, "'clamp': no place may end darker than its\n            darkest plane or brighter than its brightest.", "'clamp': where nothing is sharp, all\n            planes are averaged.")],
    # wrong output
    '15 planes handed out mirrored': [(I, "return np.rot90(a[y:y + h, x:x + w], self.turn)", "return np.rot90(a[y:y + h, x:x + w], self.turn)[:, ::-1]")],
    '16 fold ignores without=': [(I, "cmd += ['--without', without] if without else []", "pass")],
    '17 fold ignores the recipe': [(I, "        for name, value in (recipe or {}).items():", "        for name, value in {}.items():")],
    '18 numbers off by one': [(I, "self.numbers = [f['plane'] for", "self.numbers = [f['plane'] + 1 for")],
    '19 worst never measured': [(I, "float(np.abs(fold(w).light - w.whole).max())", "0.0")],
    '20 light on its side': [(I, "    a.light = w._stand(_picture(w, flat), corner)", "    a.light = np.rot90(w._stand(_picture(w, flat), corner))")],
    '21 variance handed out as its root': [(I, "self._stand(_spread(self._read(k)[-1]))", "self._stand(np.sqrt(_spread(self._read(k)[-1])))")],
    # help itself
    '22 a guard loses its words': [(H, "Deleting or compacting a capture. Ask, with the list. Shots are read, never written.", "Delete what you like.")],
    '23 by hand: a wrong recipe for retouch': [(P, 'numpy.array_equal(after[mask == 0], before[mask == 0])', 'numpy.array_equal(after, after)')],
    '24 by hand: a row of tonight.md that is gone': [(P, "('`compose`', '`S.scale`')", "('`composed`',)")],
    '25 made stack: pit named 40 px off': [(M, "round((x - WIDE / 2) * 1.0445 + WIDE / 2 + 0.4)", "round((x - WIDE / 2) * 1.0445 + WIDE / 2 + 40)")],
    '26 made stack: sharp planes off by two': [(M, "sharp = {n: round(HAIR", "sharp = {n: 2 + round(HAIR")],
    '27 made stack: another noise seed': [(M, "5000 if crossed else 1000", "5000 if crossed else 1001")],
}
only = sys.argv[3:]
for name, edits in PLANTS.items():
    if only and name.split()[0] not in only:
        continue
    copy = work / 'copy'
    shutil.rmtree(copy, ignore_errors=True)
    for part in ('scripts/bench', 'docs/proposals/agent-toolbox-4'):
        shutil.copytree(wt / part, copy / part, ignore=shutil.ignore_patterns('__pycache__'))
    for file in ('scripts/test-help.py', 'scripts/test-bench.py', 'docs/proposals/2026-12-agent-toolbox-4.md'):
        shutil.copyfile(wt / file, copy / file)
    for file, old, new in edits:
        p = copy / 'scripts/bench' / file
        text = p.read_text(encoding='utf-8')
        assert text.count(old) >= 1, (name, file, old)
        p.write_text(text.replace(old, new), encoding='utf-8')
    d = subprocess.run([sys.executable, os.environ.get('PLANT_TEST', 'scripts/test-help.py')] + os.environ.get('PLANT_ARGS', '').split(), cwd=copy, capture_output=True, text=True, encoding='utf-8', errors='replace')
    failed = sorted(set(re.findall(r'^(?:FAIL|ERROR): (\w+)|^NO (.*)', d.stderr + d.stdout, re.M)))
    print(f'{name:55} {"caught" if d.returncode else "MISSED"}  {failed}', flush=True)
shutil.rmtree(work / 'copy', ignore_errors=True)
