"""What needs Python 3.12 or 3.11 in the sources: the grammar by the parser's own older versions, f-strings by their tokens, library names by their text."""
import ast, io, pathlib, re, sys, tokenize
root = pathlib.Path(sys.argv[1]); F = 'scripts', 'shelf', 'studies', 'finishes'
lib = {'3.12': r'\bbatched\(|onexc\s*=|delete_on_close|isjunction|is_junction|sumprod|walk_up|\.walk\(top_down|case_sensitive|follow_symlinks\s*=|typing\.override|import override|sys\.monitoring|with_segments|binomialvariate|get_type_hints|sqlite3.*autocommit|\bBuffer\b.*collections|PythonFinalizationError|getsignal_',
       '3.11': r'\btomllib\b|contextlib\.chdir|StrEnum|except\s*\*|ExceptionGroup|add_note|hashlib\.file_digest|file_digest|datetime\.UTC|\bUTC\b|TaskGroup|typing import .*Self|math\.(exp2|cbrt)|operator\.call|enterContext|enterClassContext|safe_path'}
def fstrings(text):
    """New in 3.12: the quote of the f-string used again inside its braces, a backslash, a comment or a line break there."""
    stack, found = [], []
    for t in tokenize.generate_tokens(io.StringIO(text).readline):
        if t.type == tokenize.FSTRING_START:
            q = re.sub(r'^\w*', '', t.string)
            if stack and q[0] == stack[-1][0][0] and (len(stack[-1][0]) == 1 or q == stack[-1][0]): found.append((t.start[0], 'quote'))
            stack.append((q, t.start[0]))
        elif t.type == tokenize.FSTRING_END: stack.pop()
        elif stack and t.type != tokenize.FSTRING_MIDDLE:
            for q, line in stack:
                if t.type == tokenize.STRING and q in t.string: found.append((t.start[0], 'quote'))
                if '\\' in t.string: found.append((t.start[0], 'backslash'))
                if t.type == tokenize.COMMENT: found.append((t.start[0], 'comment'))
                if t.type in (tokenize.NL, tokenize.NEWLINE) and len(q) == 1: found.append((t.start[0], 'line break'))
    return sorted(set(found))
assert fstrings("f'{a['b']}'\n") and fstrings("f'{\"\\n\".join(a)}'\n") and not fstrings("f'{a[\"b\"]}' + f\"{f'{c}'}\"\n")
n = bad = 0; new = {}; names = {'3.12': [], '3.11': []}; low = {}
for f in F:
    for p in sorted((root/f).rglob('*.py')):
        text = p.read_text(encoding='utf-8'); n += 1; r = p.relative_to(root).as_posix()
        try: ast.parse(text, feature_version=(3, 11))
        except SyntaxError as e: bad += 1; print('3.11 parse:', r, e)
        if x := fstrings(text): new[r] = x
        for v, pat in lib.items():
            for i, line in enumerate(text.splitlines(), 1):
                if m := re.search(pat, line): names[v].append((r, i, m[0]))
print(n, 'files;', bad, 'refused by the parser when told 3.11')
for r, x in new.items(): print('f-string of 3.12:', r, x)
print('3.12 names:', *names['3.12'], sep='\n  '); print('3.11 names:', len(names['3.11']), sorted({(a, c) for a, b, c in names['3.11']}))
try: ast.parse("f'{a['b']}'", feature_version=(3, 11)); print('PROBE: this parser told 3.11 still accepts an f-string that only 3.12 reads')
except SyntaxError: print('PROBE: refused')
for s in ('type X = int', 'def f[T](a): pass'):
    try: ast.parse(s, feature_version=(3, 11)); print('PROBE accepted:', s)
    except SyntaxError: print('PROBE refused:', s)
