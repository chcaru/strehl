"""Take one check at a time out of the search, in a copy, and see whether a test notices.

    python removals.py [WORD ...]

With words, only the removals whose names hold one of them. Each runs the class Asking of scripts/test-help.py. It needs no
program and no card. It ends with 1 if a removal went unseen.
"""
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[3]
A, H = 'scripts/bench/asked.py', 'scripts/bench/help.py'
REMOVALS = (
    ('endings are taken off', A, '    for end in () if word in AS_THEY_ARE else ENDS:', '    for end in ():'),
    ('a printer is no print', A, '() if word in AS_THEY_ARE else ENDS', 'ENDS'),
    ('a doubled consonant is one', A, "return word[:-1] if len(word) > 3 and word[-1] == word[-2] else word", 'return word'),
    ("isn't is is not", A, '''re.sub(r"n't\\b", ' not', text.lower()''', '''re.sub(r"n't\\b", '', text.lower()'''),
    ('a curly apostrophe is one', A, ".replace('\\u2019', \"'\")", ''),
    ("the eye's is the eye", A, '''re.sub(r"'(s|re|ll|ve|d|m)\\b", '', text)''', 'text'),
    ('e-mail is email', A, ".replace('e-mail', 'email')", ''),
    ('a number is a number', A, "['0' if w.isdigit() else w if w in FILLS", "[w if w in FILLS"),
    ('a word of the same group', A, 'SAME, TYPO, SMALL = 0.5, 0.6, 0.25', 'SAME, TYPO, SMALL = 0, 0.6, 0.25'),
    ('a group counts less than the word', A, 'SAME, TYPO, SMALL = 0.5, 0.6, 0.25', 'SAME, TYPO, SMALL = 1, 0.6, 0.25'),
    ('a slip of one letter', A, 'near = [v for v in self.have if len(v) > 3 and one_off(w, v)]', 'near = []'),
    ('a slip counts less than the word', A, 'SAME, TYPO, SMALL = 0.5, 0.6, 0.25', 'SAME, TYPO, SMALL = 0.5, 1, 0.25'),
    ('the small print', A, 'SAME, TYPO, SMALL = 0.5, 0.6, 0.25', 'SAME, TYPO, SMALL = 0.5, 0.6, 0'),
    ('the small print counts less', A, 'SAME, TYPO, SMALL = 0.5, 0.6, 0.25', 'SAME, TYPO, SMALL = 0.5, 0.6, 1'),
    ('a rare word weighs more', A, 'return math.log((self.all + 1) / (n + 0.5)) / math.log(2 * self.all + 2) *', 'return 1 *'),
    ('a small word weighs less', A, '(0.35 if w in FILLS else 1)', '1'),
    ('the page', A, 'whole = PAGE * page +', 'whole ='),
    ('the nearest ways of asking', A, 'PAGE * page + WAYS * way +', 'PAGE * page +'),
    ('the second nearest', A, 'way = 0.75 * first + 0.25 * second', 'way = 0.75 * first'),
    ('all ways of a call together', A, 'WAYS * way + ALL * all_ if page', 'WAYS * way if page'),
    ('phrases of a page are ways of asking', A, '*said.get(name, ())', ''),
    ('the share of the question that is met', A, 'return whole * hit ** MET', 'return whole'),
    ('small words weigh little in that share', A, 'whole * (LOW if w in STILL else 1)', 'whole'),
    ('a way that is not ours has no page', A, 'else OUTSIDE * ((PAGE + WAYS) * way + ALL * all_)', 'else WAYS * way + ALL * all_'),
    ('and must meet the question as well', A, 'if p[0] is not None or p[-1] >= AS_WELL * most', ''),
    ('too weak is nothing', A, 'if max(call, out) < ENOUGH:', 'if max(call, out) <= 0:'),
    ('a call near to it is not told away', A, 'if out > call and call < BESIDE * out:', 'if out > call:'),
    ('what is outside is told so', A, 'if out > call and call < BESIDE * out:', 'if False:'),
    ('a weak first is a guess', A, "'doubt' if near or call < DOUBT or second", "'doubt' if near or second"),
    ('a close second makes it a guess', A, 'or second >= CLOSE * call and call < CLEAR', ''),
    ('unless the first is clear', A, 'and call < CLEAR', ''),
    ('what else it may be is named', A, 'near = about if out >= BESIDE * call else', 'near = ""if True else'),
    ('a strong call is named under outside', H, 'best = [f for f in best[:3] if f[0] >= DOUBT]', 'best = []'),
    ('and a weak one is not', H, 'best = [f for f in best[:3] if f[0] >= DOUBT]', 'pass'),
    ('a guess says so', H, "elif how == 'doubt':", 'elif False:'),
    ('the other reading is said', H, "if how == 'doubt' and about:", 'if False:'),
    ('the way by hand', H, '(asker.says[about] if outside else BY_HAND)', "(asker.says[about] if outside else '')"),
    ('why it is outside', H, '(asker.says[about] if outside else BY_HAND)', 'BY_HAND'),
    ('it is written down', H, "f.write(words.replace('\\n', ' ') + '\\n')", 'pass'),
    ('far names are left out', H, 'if f[0] >= calls[0][0] * (0.35 if k < 3 else 0.6)]', ']'),
    ('the fourth must lie nearer', H, '(0.35 if k < 3 else 0.6)', '0.35'),
    ('by hand only what lies near', H, 'if name in _planned() and score >= best[0][0] * 0.75:', 'if name in _planned():'),
    ('by hand at all', H, 'if name in _planned() and score >= best[0][0] * 0.75:', 'if False:'),
    ('the shelf is not wronged', H, 'if tools and not a_tool and not outside:', 'if tools:'),
    ('a tool is shown', H, 'elif tools and not outside:', 'elif False:'),
)


def main():
    asked = [r for r in REMOVALS if not sys.argv[1:] or any(w in r[0] for w in sys.argv[1:])]
    unseen = []
    with tempfile.TemporaryDirectory() as t:
        copy = pathlib.Path(t)
        for part in ('scripts', 'shelf', 'studies', 'finishes', 'docs/proposals', 'experiments/agent-toolbox-build/find', 'experiments/agent-toolbox-build/masters'):
            if (ROOT / part).is_dir():
                shutil.copytree(ROOT / part, copy / part, ignore=shutil.ignore_patterns('__pycache__'))
        (copy / 'crates/strehl-cli/src').mkdir(parents=True)
        shutil.copy(ROOT / 'crates/strehl-cli/src/switches.toml', copy / 'crates/strehl-cli/src')

        def run():
            env = {**os.environ, 'PYTHONIOENCODING': 'utf-8', 'PYTHONDONTWRITEBYTECODE': '1'}
            return subprocess.run([sys.executable, copy / 'scripts/test-help.py', 'Asking'], capture_output=True, text=True, encoding='utf-8', env=env)
        whole = run()
        if whole.returncode:
            sys.exit(f'the tests fail before anything is taken out:\n{whole.stderr[-3000:]}')
        for name, file, old, new in asked:
            text = (copy / file).read_text(encoding='utf-8')
            if text.count(old) != 1:
                sys.exit(f'{name}: its text stands {text.count(old)} times in {file}')
            (copy / file).write_text(text.replace(old, new), encoding='utf-8')
            said = run()
            (copy / file).write_text(text, encoding='utf-8')
            by = sorted({line.split()[1] for line in said.stderr.splitlines() if line.startswith(('FAIL: ', 'ERROR: '))})
            print(f'{"seen  " if said.returncode else "UNSEEN"} {name}: {", ".join(by)}', flush=True)
            if not said.returncode:
                unseen.append(name)
    print(f'{len(asked) - len(unseen)} of {len(asked)} removals were seen')
    sys.exit(bool(unseen))


main()
