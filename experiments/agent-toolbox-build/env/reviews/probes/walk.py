"""My own walk. walk.py ROOT : every import, where it stands, and imports in texts and in files that are not .py"""
import ast, re, sys, pathlib, collections, importlib.util
root = pathlib.Path(sys.argv[1]); F = 'scripts', 'shelf', 'studies', 'finishes'
own = {p.stem for f in F for p in (root/f).rglob('*.py')} | {p.parent.name for f in F for p in (root/f).rglob('__init__.py')}
hits = collections.defaultdict(lambda: collections.defaultdict(list)); n = 0; bad = []; shadow = collections.defaultdict(set)
def visit(node, file, place):
    for c in ast.iter_child_nodes(node):
        p = place
        if isinstance(c, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)): p = 'function'
        elif isinstance(c, ast.Try): p = place + '+try' if '+try' not in place else place
        names = []
        if isinstance(c, ast.Import): names = [a.name for a in c.names]
        elif isinstance(c, ast.ImportFrom) and c.level == 0: names = [c.module]
        elif isinstance(c, ast.Call):
            fn = ast.unparse(c.func)
            if re.search(r'import_module|__import__|find_spec|importorskip', fn):
                names = [c.args[0].value] if c.args and isinstance(c.args[0], ast.Constant) else []
                if not names: bad.append((file, c.lineno, ast.unparse(c)[:90]))
                p += '+dynamic'
        elif isinstance(c, ast.Constant) and isinstance(c.value, str):
            for m in re.finditer(r'(?:^|[;\n"\'(:])\s*(?:import|from)\s+([A-Za-z_][\w]*)(?=[\s.,;]|$)', c.value):
                t = m[1]
                if t not in sys.stdlib_module_names and t not in own: hits[t][file].append((c.lineno, 'TEXT'))
        for m in names:
            t = m.split('.')[0]
            if t in sys.stdlib_module_names: continue
            if t in own: shadow[t].add(file); continue
            hits[t][file].append((c.lineno, p))
        visit(c, file, p)
for f in F:
    for file in sorted((root/f).rglob('*.py')):
        n += 1; visit(ast.parse(file.read_text(encoding='utf-8')), file.relative_to(root).as_posix(), 'top')
print(n, 'files')
for k, v in sorted(hits.items()):
    real = {a: b for a, b in v.items() if any(p != 'TEXT' for _, p in b)}
    print(f'{k}: {len(real)} files; bench: ' + '; '.join(f"{a[14:]} {sorted({p for _, p in b})}" for a, b in v.items() if a.startswith('scripts/bench/')))
    if len(v) <= 6: print('    ', {a: b[:3] for a, b in v.items()})
print('dynamic without a constant:', *bad, sep='\n  ')
third = 'numpy cv2 tifffile PIL scipy psutil fontTools imageio rawpy exifread pypdfium2 websocket playwright imagecodecs fitz pymupdf'.split()
print('own files that shadow a third-party name:', [t for t in own if t in third or (t in shadow and importlib.util.find_spec(t))])
print('other files:', collections.Counter(p.suffix for f in F for p in (root/f).rglob('*') if p.is_file()))
for f in F:
    for p in (root/f).rglob('*'):
        if p.is_file() and p.suffix in ('.sh', '.ps1', '.toml', '.md', '.txt', '.json', '.html', '.js'):
            for m in re.finditer(r'(?m)^\s*(?:import|from)\s+(\w+)|pip install[^\n]*|requires[^\n]*python[^\n]*', p.read_text(encoding='utf-8', errors='replace')):
                if m[1] not in sys.stdlib_module_names or m[1] is None: print('  ', p.relative_to(root), m[0].strip()[:120])
