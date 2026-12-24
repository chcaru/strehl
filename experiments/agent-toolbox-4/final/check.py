"""Checks the final toolbox text and its side files.   python check.py REPO

Fails on: more than 810 lines, a link or picture that is not there, a heading that a link names and nobody wrote,
an em dash, "we", a clock time, a table with rows of unequal width or broken by an
empty line, a missing final newline, Python that does not
parse, TOML that does not parse, wishes that are not 1 to 90, a call by its old name (draw, S.panes, how=, the field mirror), a word table without one of the eighteen calls.
Notes and reviews that lie on other branches until they are merged are only counted (LATER).
It cannot say whether a claim is true.   python check.py --self-test   shows that each check can fail.
"""
import ast
import pathlib
import re
import sys
import tomllib

CALLS = 'look renders lost window field fold develop layer retouch compose peek ask keep undo offer shelf use put'.split()

LATER = set('agency.md shelf.md pictures.md one-design.md review-agency.md review-shelf.md review-pictures.md '
            'review-one.md review-engine.md review-cold.md review-cold-2.md '
            'compose.md synthetic.md thirty.md situations.md trial-dragonfly.md trial-butterfly.md '
            'invent-agent.md invent-outputs.md invent-physics.md trial-lanternfly.md'.split())


def slug(h):
    h = re.sub(r'[`*]', '', h.strip().lower())
    return re.sub(r'[^\w\- ]', '', h).replace(' ', '-')


def problems(path, text, limit=None):
    out = []
    lines = text.split('\n')
    if not text.endswith('\n') or text.endswith('\n\n'):
        out.append('final newline')
    if limit and len(lines) - 1 > limit:
        out.append('%d lines, limit %d' % (len(lines) - 1, limit))
    if '\u2014' in text or '\u2013' in text:
        out.append('a long dash')
    prose = re.sub(r'```.*?```', '', text, flags=re.S)
    for w in re.finditer(r'\b([Ww]e|[Oo]ur|[Uu]s)\b|\b\d{1,2}:\d\d\b', prose):
        out.append('word %r' % w.group(0))
    for l in prose.split('\n'):
        if len(l) > 122 and not l.startswith(('|', '![')) and '](' not in l:
            out.append('long line: ' + l[:60])
    for m in re.finditer(r'\]\(([^)\s]+)\)', prose):
        target, _, anchor = m.group(1).partition('#')
        if '://' in target:
            continue
        f = (path.parent / target).resolve() if target else path
        if not f.exists() and 'experiments' in f.parts and 'agent-toolbox-4' in f.parts and f.name in LATER:
            print('   on another branch: ' + f.name)
        elif not f.exists():
            out.append('no such file: ' + target)
        elif anchor and anchor not in [slug(h) for h in re.findall(r'(?m)^#+ (.*)$', f.read_text(encoding='utf-8'))]:
            out.append('no such heading: ' + m.group(1))
    for old in re.finditer(r'\bdraw\(|S\.panes|`draw`|\bhow=|`parts`|`mirror`|field\(S, .mirror[^s]|mirror\(', text):
        if path.name != 'carried-over.md':
            out.append('old word: ' + old.group(0))
    width = None
    for i, l in enumerate(lines):
        n = l.replace('\\|', '').count('|') if l.startswith('|') else None
        if n and width and n != width:
            out.append('table row: ' + l[:60])
        if n and not width and not re.match(r'\|[ :|-]+\|$', lines[i + 1]):
            out.append('table without a head, or broken by an empty line: ' + l[:60])
        width = n
    for kind, code in re.findall(r'```(\w+)\n(.*?)```', text, flags=re.S):
        try:
            ast.parse(code) if kind == 'python' else tomllib.loads(toml(code)) if kind == 'toml' else None
        except (SyntaxError, tomllib.TOMLDecodeError) as e:
            out.append('%s does not parse: %s' % (kind, e))
    return out


def toml(code):
    """The texts put several keys on one line to save room; one key a line for the parser."""
    return re.sub(r'(?<=\S) {2,}(?=\w+ *=)', '\n', code)


def wishes(text):
    n = [int(x) for x in re.findall(r'(?m)^\| (\d+) \|', text.split('## What is only half answered')[0])]
    return [] if n == list(range(1, 91)) else ['wishes are %s' % n]


def main(root):
    docs = pathlib.Path(root) / 'docs/proposals'
    top = docs / '2026-12-agent-toolbox-4.md'
    files = [(top, 810)] + [(f, None) for f in sorted((docs / 'agent-toolbox-4').glob('*.md'))]
    bad = 0
    for f, limit in files:
        t = f.read_text(encoding='utf-8')
        p = problems(f, t, limit)
        if f.name == 'wishes.md':
            p += wishes(t)
        if f.name in ('words.md', top.name):
            p += ['call missing: ' + c for c in CALLS if '`%s' % c not in t]
        bad += len(p)
        print('%-28s %4d lines  %s' % (f.name, t.count('\n'), 'ok' if not p else '; '.join(p)))
    return bad


def self_test():
    here = pathlib.Path(__file__).resolve()
    for name, text, limit in [('lines', 'a\n' * 5, 3), ('link', '[a](nothing.md)\n', None), ('dash', 'a \u2014 b\n', None),
                              ('we', 'and we go\n', None), ('time', 'at 14:23\n', None), ('old word', 'draw(S)\n', None), ('old field', "field(S, 'mirror')\n", None), ('newline', 'a', None),
                              ('table', '| a | b |\n| a |\n', None), ('broken table', '| a | b |\n| --- | --- |\n| 1 | 2 |\n\n| 3 | 4 |\n', None),
                              ('python', '```python\nf(\n```\n', None),
                              ('toml', '```toml\na = = 1\n```\n', None), ('long', 'x ' * 80 + '\n', None)]:
        assert problems(here, text, limit), name + ' passed and should not'
    assert not problems(here, 'plain\n\n| a |\n| --- |\n| b |\n'), 'a good text failed'
    assert wishes('| 1 | a |\n| 3 | b |\n'), 'wishes passed and should not'
    print('each check fails on its bad input')


if __name__ == '__main__':
    if sys.argv[1] == '--self-test':
        self_test()
    else:
        sys.exit(1 if main(sys.argv[1]) else 0)
