"""Takes the checks and clauses of the two calls out, one at a time, in a COPY of scripts/, and runs the lane's own set there. What stays green is held by no test of that set.

    bash run.sh removals.py            all; or the names of some; rest N: from the Nth on, without those that the lane's own script takes out
An old piece that is not found exactly once stops the run before any test: then the probe is wrong, and not the lane."""
import os
import pathlib
import re
import shutil
import subprocess
import sys
import time

HERE, ROOT = pathlib.Path(__file__).resolve().parent, pathlib.Path(__file__).resolve().parents[5]
COPY = pathlib.Path(os.environ['REVIEW_OUT']) / 'copy'
R, B, F, K, E = ('scripts/bench/%s.py' % n for n in ('retouch', 'bodies', 'field', 'joints', 'edges'))
CUTS = {
    'nothing': (R, '', ''),
    'glow is wiped': (R, "    if len(i):  ", "    if False:  "),
    'glow only where bare ground lies beyond': (R, 'ok[open_[out]] = True', 'ok[:] = True'),
    'glow is dimmer than the skin beyond it': (R, 'on[on] = dim[oi[on], oj[on]]', 'pass'),
    'lone px among the glow go too': (R, 'hole = more | near & ~hole & ~bare & dim & ~stays', 'hole = more'),
    'skin that stays keeps its rim': (R, '& dim & ~stays &', '& dim &'),
    'a bone that does not turn keeps its px': (R, '& (np.hypot(bx - X, by - Y) < 1e-6)', '& False'),
    'a move to nowhere changes nothing': (R, "if step['by'] == 'itself' and all(", 'if False and all('),
    'ground beside a part stays behind': (R, 'if (lets < 1).any():', 'if False:'),
    'the crisp edge of what stays': (R, 'named = _crisp(np.max(', 'named = (np.max('),
    'the body says how its edge runs': (R, "if step['stays'] else None        #", 'if False else None        #'),
    'the order of the body counts': (R, "under = above if ask['under'] is None", "under = [] if ask['under'] is None"),
    'what a part on top hides stays': (R, 'kept = cv2.erode(', 'kept = 0 * cv2.erode('),
    'the gate': (R, '        raise no\n', ''),
    'the gate asks every made edge': (R, 'made, places = _made_edges(found) or []', 'made, places = ends or []'),
    'the gate wants each edge named': (R, 'if some := [e for e in made if not any(at(e, p) for p in places)]:', 'if some := [e for e in made if not places]:'),
    'accept= of a wrong place is refused': (R, 'if wrong := [p for p in places if not any(at(e, p) for e in made)]:', 'if wrong := []:'),
    'the record keeps what was accepted': (R, "ask['accepted'] = _accepted(", '_accepted('),
    'skin that fills the frame is no ground': (R, 'if off <= NOISE * top / 255 else', 'if True else'),
    'black in a full frame is ground': (R, 'if black.mean() > .05:', 'if False:'),
    'given light covers the part': (R, 'if has[0] > need[0] or', 'if False and has[0] > need[0] or'),
    'named too wide is told': (R, 'if wide > 1 and', 'if False and'),
    'a squeezed joint is told': (R, '.max() >= SQUEEZE:', '.max() >= 999:'),
    'joints from the tip are told': (R, 'if lies == [False, True]:', 'if False:'),
    'what lies over is told': (R, "if some := [f'{n} px of {name}'", "if some := False and [f'{n} px of {name}'"),
    'what lies under is told': (R, 'if any(((e > .5) & (m > .5)).any()', 'if False and any(((e > .5) & (m > .5)).any()'),
    'hidden skin that is drawn is told': (R, "if step['mark'] != 'drawn' and (n :=", "if False and (n :="),
    'hidden skin that is drawn is marked so': (R, "np.where(new, MARKS.index('drawn'), MARKS.index(step['mark']))", "MARKS.index(step['mark'])"),
    'hidden px do not travel': (R, 'if not (on & over).any():', 'if True:'),
    'px beside what hides are no witness': (R, 'over = cv2.dilate(over.astype(np.uint8), disc(3)) > 0', 'pass'),
    'hidden skin is mirrored': (R, 'to = np.where(far_enough[:, None], to,', 'to = np.where(far_enough[:, None] & False, to,'),
    'hidden px without a witness are taken back': (R, 'lost[i, j] = inside & ~got', 'pass'),
    'a part wholly hidden is refused': (R, 'if not got.any() and not k:', 'if False:'),
    'a lender wholly hidden is refused': (R, '        if not got.any():\n            raise ValueError(f\'{lender["name"]!r}', '        if False:\n            raise ValueError(f\'{lender["name"]!r}'),
    'a lender lends no px of what lies on it': (R, 'got, way = _took(*m, ups, p)', 'got, way = m[0], None'),
    'light of both goes with the lower part': (R, 'ups)), disc(2)) > 0', 'ups)), disc(0)) > 0'),
    'a part turned twice lies where it was laid': (R, 'place = whole if others else lies', 'place = lies'),
    'under= of a part of no body': (R, "if not others and ask['under']:", 'if False:'),
    'a cut in drawn skin is judged by it': (R, "    if piece['took'] is not None:  ", '    if False:  '),
    'many places are read': (R, 'if X.ndim == 2 and max(X.shape) < 32000:', 'if True:'),
    'real skin beside the hole': (R, 'got = min(tool._patches(', 'raise ValueError; got = min(tool._patches('),
    'a ground with its own light and grain': (R, 'if (mid == 0).all() and not v[bare].any():', 'if True:'),
    'px that no step names stop it': (R, 'if stray := int((differs & (self.marks == 0)).sum()):', 'if (stray := 1) and False:'),
    'marks of px that came back are off': (R, 'self.marks[~differs] = 0', 'pass'),
    'the file is read again': (R, 'if (np.asarray(Covering._read(part, tiff)) != a).any():', 'if False:'),
    'another rule of the bones is refused': (R, "if note.get('rule') != RULE:", 'if False:'),
    'a first picture that changed is refused': (R, "if not first.is_file() or ph.fingerprint(first) != note['first']['sha256']:", 'if False:'),
    'a file changed since is a first picture': (R, "if not note or note.get('sha256') != sha:", 'if not note:'),
    'a master is refused': (R, 'if _kind(path) and ph.is_master(path):', 'if False:'),
    'closed places, the first door': (R, '    closed.refuse(out)\n', ''),
    'closed places, both doors': (R, ('    closed.refuse(out)\n', 'with closed.new(out) as part:'), ('', "with __import__('unittest.mock').mock.patch.object(closed, 'refuse', pathlib.Path), closed.new(out) as part:")),
    'side files are not written over': (R, "'.marks.png'))):\n        if p.exists():", "'.marks.png'))):\n        if p.exists() and p == out:"),
    'a part of another size is refused': (R, 'if part.S is not None and tuple(part.S.size) != (W, H):', 'if False:'),
    'sharp= of another size is refused': (R, 'if a.shape[1::-1] != size:', 'if False:'),
    'given light has three colours': (R, 'if by.light.ndim != 3 or by.light.shape[2] != 3:', 'if False:'),
    'a lender has as many joints': (R, 'if len(lender.joints) != len(joints if joints is not None else where.joints):', 'if False:'),
    'a lender without joints is refused': (R, "if getattr(lender, 'joints', None) is None:", 'if False:'),
    'light=place changes the light': (R, "if step['light'] == 'place':", 'if False:'),
    'light=place without skin is refused': (R, 'if min(a.sum(), b.sum()) < 50:', 'if False:'),
    'a stretched bone is named': (R, '        if stretch:\n', '        if False:\n'),
    'a joint too tight is named': (R, "if tight := J.Bend(here, to, pieces[0]['half']).tight:", 'if False:'),
    'what went along is named': (R, 'if len(names) > 1:', 'if False:'),
    'not known, in the record': (R, "return dict(made='not known', carried='not known', at='not known', said=first)", 'return dict(made=0, carried=0, at=[], said=first)'),
    'the shot goes along with the light': (R, '    out = np.array(shot[c])\n', '    return here\n'),
    'earlier steps move the shot': (R, 'shot = _along(s, shot, (0, 0))', 'pass'),
    'the giver is handed to the judge': (R, 'giver=giver, inside=on', 'giver=None, inside=on'),
    'under= holds a part on top': (R, 'seen = [v * free if over is None or k in over else v for k, v in enumerate(seen)]', 'pass'),
    'each piece goes by its own place in the order': (R, 'v * free if over is None or k in over else v', 'v * free'),
    'cut ends are named': (R, 'return [e for e in made if beside(e.box)]', 'return []'),
    'cut ends are those at a cut': (R, 'return [e for e in made if beside(e.box)]', 'return made'),
    'ground of an upper part hides nothing': (R, 'm * _off_ground(base, m, ground), (x, y)', 'm, (x, y)'),
    'a pattern is measured': (R, "bool(said['kind'] == 'skin' and band.std() > PATTERN)", 'False'),
    'a cover along a line has limits': (R, "if said['strange'] <= STRANGE and said['unlike'] <= UNLIKE:", 'if True:'),
    'along= is held to .27': (R, 'if new <= NEW and (best is None', 'if (best is None'),
    'along= takes the best': (R, '(best is None or new < best[0])', '(best is None)'),
    'nothing beside a master': (R, "if out.parent.is_dir() and any(p.suffix.lower()", "if False and any(p.suffix.lower()"),
    'a part off the page is refused': (R, '    _stays_on_the_page(a, step, ground)\n', ''),
    'only ground may leave the page': (R, 'if n := int((np.abs(light - ground[0]).max(-1) > ground[1]).sum()):', 'if n := len(light):'),
    'what does nothing is refused': (R, "if some := [k for k, on in asked.items() if on]:", 'if some := []:'),
    'light of another depth is scaled': (R, 'light.astype(np.uint16) * 257 if bits[1] == 16', 'light if bits[1] == 16'),
    'light of 16 bits is scaled down': (R, 'else np.rint(light / 257)', 'else light'),
    'light in other numbers is refused': (R, 'if light.dtype not in (np.uint8, np.uint16):', 'if False:'),
    'a count goes stale': (R, "s if s['n'] < first else s | stale for s", 's for s'),
    'a count before the step stands': (R, "s if s['n'] < first else s | stale for s", 's | stale for s'),
    'a step that changed nothing claims no look': (R, '    if not found.asked:', '    if False:'),
    'a cover goes along the line': (R, 'to = tuple(int(v) for v in np.round(d * s))', 'to = tuple(int(v) for v in np.round(d[::-1] * s))'),
    'numbers of a map are not mixed': (R, "if a.dtype.kind == 'f':", 'if True:'),
    'what a leg left in a map is filled': (R, 'if gone.any() and not gone.all():', 'if False:'),
    'joints go through earlier steps': (R, 'if row.max() > .25:', 'if False:'),
    'masks go through earlier steps': (R, 'big[at[1] - t:', 'return m, at\n        big[at[1] - t:'),
    'why must be said': (R, "    if not str(why).strip():\n            raise ValueError('say what was wrong", "    if False:\n            raise ValueError('say what was wrong"),
    'strength has bounds': (R, 'if not 0 < strength <= 1:', 'if False:'),
    'a JPEG is refused': (R, "if path.suffix.lower() not in ('.tif', '.tiff', '.png'):", 'if False:'),
    'the kind of the file stays': (R, "if _kind(out) != _kind(base['path']):", 'if False:'),
    'a picture of one colour is refused': (R, 'if a.dtype not in (np.uint8, np.uint16) or a.ndim != 3:', 'if False:'),
    'who made given light': (R, '    if not str(who).strip():', '    if False:'),
    'chosen or drawn, no other mark': (R, "if mark not in ('drawn', 'chosen'):", 'if False:'),
    'light is not blurred': (R, 'lights.append(_at(np.ascontiguousarray(src, np.float32), at, bx, by, cv2.INTER_LANCZOS4, None))', 'lights.append(_at(np.ascontiguousarray(src, np.float32), at, bx, by, cv2.INTER_LINEAR, None))'),
    'where: a part that lies nowhere is said': (R, "raise LookupError(f'no part {part!r} lies at ({x}, {y}) by any step')", 'pass'),
    'a stranger as holder is refused': (B, "if p.get('hangs_on') is not None and p['hangs_on'] not in parts:", 'if False:'),
    'all names are asked before one is written': (F, "            S.may_keep('masks', n)                  # all are asked before one is written\n", '            pass\n'),
    'a kept word is no part': (F, "if n in ELSEWHERE or n in ('master', 'depth', 'placement', 'picture', 'body'):", 'if False:'),
    'a strange word in a part is refused': (F, "if strange := set(p) - {'points', 'hangs_on', 'joints', 'edge'}:", 'if False:'),
    'joints on one place are refused': (K, 'if len(p) > 1 and np.hypot(*np.diff(p, axis=0).T).min() < 2:', 'if False:'),
    'an arc stays on its bone': (K, 'MOST = .48', 'MOST = 9.'),
    'a half width goes in steps': (K, 'out.append(float(LEAST * STEP ** np.round(np.log(wide / LEAST) / np.log(STEP) + .25)))', 'out.append(float(wide))'),
    'an edge of another size is refused': (E, 'if p.a.shape[:2] != a.a.shape[:2] or tuple(p.corner) != tuple(a.corner):', 'if False:'),
    'blocks lie off what was named': (E, 'moved[c] & ~off[c] &', 'moved[c] &'),
    'a chain is made whole first': (E, 'AROUND, TILE = 24, 512', 'AROUND, TILE = 4, 512'),
}


def changed(name):
    file, old, put = CUTS[name]
    text = (ROOT / file).read_text('utf-8')
    for a, b in zip(*((x,) if isinstance(x, str) else x for x in (old, put))):
        if a and text.count(a) != 1:
            raise LookupError(f'{name}: {text.count(a)} places hold {a[:90]!r}')
        text = text.replace(a, b) if a else text
    return file, text


BY_THE_AUTHOR = {'glow is wiped', 'the order of the body counts', 'what a part on top hides stays', 'the gate', 'the gate asks every made edge', 'accept= of a wrong place is refused', 'skin that fills the frame is no ground',
                 'black in a full frame is ground', 'given light covers the part', 'named too wide is told', 'a squeezed joint is told', 'joints from the tip are told', 'hidden skin that is drawn is marked so', 'hidden px do not travel',
                 'light of both goes with the lower part', 'a part turned twice lies where it was laid', 'many places are read', 'cut ends are named', 'cut ends are those at a cut', 'nothing beside a master', 'a part off the page is refused',
                 'what does nothing is refused', 'along= is held to .27', 'a count goes stale', 'a step that changed nothing claims no look'}     # taken out one at a time by the lane's own without-the-mends.py


def run(first=False):
    """(names of the tests that are red, how many ran, what was said)."""
    got = subprocess.run([sys.executable, '-B', str(HERE / 'under.py'), str(COPY / 'scripts/test-bench-retouch.py'), *(['-f'] if first else [])], capture_output=True, text=True, encoding='utf-8', errors='replace', cwd=COPY)
    ran = re.search(r'^Ran (\d+)', got.stderr, re.M)
    return set(re.findall(r'^(?:FAIL|ERROR): (\w+)', got.stderr, re.M)), int(ran[1]) if ran else 0, got.stderr


def main(names):
    ready, wrong = {}, []
    for n in names:
        try:
            ready[n] = changed(n)
        except LookupError as no:
            wrong.append(str(no))
    if wrong:
        sys.exit('the probe is wrong:\n' + '\n'.join(wrong))
    if names == ['nothing'] or COPY.exists():
        print(len(CUTS), 'cuts are known')
    if COPY.exists():
        shutil.rmtree(COPY)                             # the reviewer's own scratch
    (COPY / 'crates/strehl-cli/src').mkdir(parents=True)
    shutil.copytree(ROOT / 'scripts', COPY / 'scripts', ignore=shutil.ignore_patterns('__pycache__'))
    shutil.copy2(ROOT / 'crates/strehl-cli/src/switches.toml', COPY / 'crates/strehl-cli/src')
    before, ran, said = run()                           # a test that is red with nothing cut holds nothing
    print(f'nothing cut: {ran} ran, red: {sorted(before)}' + ('' if ran else said[-900:]), flush=True)
    for name in names:
        if name == 'nothing':
            continue
        file, text = ready[name]
        (COPY / file).write_text(text, 'utf-8', newline='\n')
        red, ran, said = run(True)        # it stops at the first red test, so more may ask for the same
        (COPY / file).write_bytes((ROOT / file).read_bytes())
        new = sorted(red - before)
        print(f'{"held" if new or not ran else "STAYS GREEN":12} {name}: {ran} ran, red: {", ".join(new)}' + ('' if ran else '\n' + said[-600:]), flush=True)


if sys.argv[1:] == ['look']:
    for n in CUTS:
        try:
            changed(n)
        except LookupError as no:
            print(no)
    print('looked at', len(CUTS))
else:
    main([n for n in list(CUTS)[int(sys.argv[2]):] if n not in BY_THE_AUTHOR] if sys.argv[1:2] == ['rest'] else sys.argv[1:] or list(CUTS))
