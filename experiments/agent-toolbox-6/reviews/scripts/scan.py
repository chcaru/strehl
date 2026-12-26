import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import re, os, glob, base64, io
P = re.compile(r'([A-Za-z]:[\\/](?![/*])|/c/|/g/|strehl-work|strehl-scratch|\bUsers\b|\bchris|caruso|stack-[0-9]|strehl-[0-9]|cyphog|sternocera|javanica|chrysina|chrysochroa|buprest|eupatorus|ebay|\bseller|@gmail|@live|localhost|https?:|wss?:|fetch\(|XMLHttp|import\(|@font-face|\.woff|<link|<script src|url\(|sendBeacon|WebSocket|localStorage)', re.I)
B64 = re.compile(r'[A-Za-z0-9+/=]{200,}')
root = r'G:\strehl-work\tb-review-wild2\src'
b = r'G:\strehl-work\tb-wild2\bundle'
files = [f for f in glob.glob(root + r'\**\*', recursive=True) if f.endswith(('.py', '.md', '.toml', '.html'))]
files += [f for f in glob.glob(b + r'\*') if f.endswith(('.html', '.md', '.txt'))]
for f in files:
    s = open(f, encoding='utf-8', errors='replace').read()
    blobs = [m.group(0) for m in B64.finditer(s)]
    t = B64.sub('<B64>', s)
    print('==', f.split('\\', 3)[-1], len(s), 'blobs', len(blobs))
    if f.endswith('.html') and '\\bundle\\' in f:
        out = os.path.join(r'G:\strehl-work\tb-review-wild2', 'strip-' + os.path.basename(f) + '.txt')
        open(out, 'w', encoding='utf-8').write(t)
        for i, x in enumerate(blobs):
            d = base64.b64decode(x + '=' * (-len(x) % 4))
            print('   blob', i, len(d), d[:12], [k for k in (b'Exif', b'xmp', b'ICC', b'tEXt', b'iTXt', b'eXIf', b'C:\\', b'Users', b'chris') if k in d])
    for m in P.finditer(t):
        a = max(0, m.start() - 50); print('   ', t.count('\n', 0, m.start()) + 1, repr(t[a:m.end() + 70]))
