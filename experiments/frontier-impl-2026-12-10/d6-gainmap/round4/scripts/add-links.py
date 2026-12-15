"""Lane d6-gainmap, owner's page: add, on the moth and the scarab, a second link to the place where the new file
differs most from today's (the delta review of round 3: moth (2000, 1250) deltaE ITP 4.21, scarab (150, 450) 2.89;
400 px windows, top-left corners). The existing lines and links stay; nothing else changes."""
import pathlib

P = pathlib.Path('C:/strehl-scratch/impl/d6-gainmap/for-owner/index.html')
html = P.read_text(encoding='utf-8')
ADD = {
    'Green scarab': (150, 450, 'the blue front leg on the left, where it meets the black ground'),
    'Sunset moth': (2000, 1250, 'the orange hairs and legs at the lower right, where they meet the black ground'),
}
for name, (x, y, words) in ADD.items():
    marker = f'Where the new file differs most from today\'s: {words}'
    if marker in html:
        continue
    i = html.index(f'<h2>{name}</h2>')
    j = html.index('<p class="dark">', i)
    k = html.index('</p>', j) + len('</p>')
    line = (f'<p class="dark">{marker} (x {x} to {x + 400}, y {y} to {y + 400}). '
            f'<a href="#" onclick="jump(this, {x}, {y}); return false;">Move the windows there</a>.</p>')
    html = html[:k] + line + html[k:]
P.write_text(html, encoding='utf-8', newline='\n')
print(html.count('<p class="dark">'), 'dark lines')
