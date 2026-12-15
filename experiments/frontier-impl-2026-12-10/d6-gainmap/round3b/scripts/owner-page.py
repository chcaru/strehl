"""Lane d6-gainmap: refresh the owner's check page (kept by the review) for head 4782da4f7. The gain-map files are
replaced by this head's (the export's default design: offsets 1/64, ground 6 stops down, gamma 1); today's HDR
file and the SDR export are byte-identical to the page's and stay. Layout and labels are kept. Under each
picture one plain line says where its deepest shadows are (results/darkest.json), with a local link that moves
the three windows there. No network reference; nothing is opened.
"""
import hashlib
import json
import pathlib
import re
import shutil

S = pathlib.Path('C:/strehl-scratch/impl/d6-gainmap')
P = S / 'for-owner'
dark = json.loads((S / 'results' / 'darkest.json').read_text())
WORDS = {
    'harl': 'the dark backdrop at the top edge, above the beetle\'s left end',
    'moth': 'the dark hairy body along the bottom edge, left of the green patch',
    'scarab': 'the right end of the body, where the head meets the wing cases',
}
NAMES = {'harl': 'Harlequin beetle', 'moth': 'Sunset moth', 'scarab': 'Green scarab'}

for tag in ('harl', 'moth', 'scarab'):
    shutil.copyfile(S / 'web' / tag / 'web-gm.avif', P / tag / 'gain-map.avif')

html = (P / 'index.html').read_text(encoding='utf-8')
html = html.replace(
    "In a dark room, also compare the darkest background beside the subject (the harlequin's lower left, the moth's "
    "lower edge): the right-hand picture may look darker or blotchier there than the left-hand one.",
    "In a dark room, also compare the darkest places (the line under each picture says where; its link moves the "
    "windows there): the right-hand picture may look darker or blotchier there than the left-hand one.")
html = re.sub(r"<p>Files: .*?</p>",
              "<p>Files: Strehl's own Web exports (2546 px, quality 100) at the owner's Web settings. Today's file and "
              "the SDR export are as before; the new file was rewritten on 2026-12-14 by the gain-map build 4782da4f7 "
              "(smaller than the first one, the same picture).</p>", html, flags=re.S)
html = re.sub(r'<p class="dark">.*?</p>', '', html)
for tag, name in NAMES.items():
    d = dark[tag]
    line = (f'<p class="dark">Darkest place: {WORDS[tag]} (x {d["x"]} to {d["x"] + 400}, y {d["y"]} to '
            f'{d["y"] + 400} of 2546 x 1697). <a href="#" onclick="jump(this, {d["x"]}, {d["y"]}); return false;">'
            f'Move the windows there</a>.</p>')
    i = html.index(f'<h2>{name}</h2>')
    j = html.index('\n', i)
    html = html[:j] + line + html[j:]
if 'function jump(' not in html:
    html = html.replace('<script>\n', '''<script>
function jump(a, x, y) {
  let row = a.closest('p').previousElementSibling;
  while (row && !row.classList.contains('row')) row = row.previousElementSibling;
  for (const w of row.querySelectorAll('.win')) { w.scrollLeft = x; w.scrollTop = y; }
}
''', 1)
if '.dark {' not in html:
    html = html.replace('p { max-width: 1700px; }',
                        'p { max-width: 1700px; }\n.dark { margin: 6px 0 18px; }\na { color: #8cf; }')
(P / 'index.html').write_text(html, encoding='utf-8', newline='\n')
assert 'http' not in html.lower().replace('http-equiv', '')
lines = []
for f in sorted(P.rglob('*')):
    if f.is_file():
        lines.append(f'{hashlib.sha256(f.read_bytes()).hexdigest()} {f.relative_to(P).as_posix()}')
(S / 'results' / 'for-owner-sha256.txt').write_text('\n'.join(lines) + '\n')
print('\n'.join(lines))
