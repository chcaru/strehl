"""Review of the d6-gainmap build (7710e5465): the owner's check page, refreshed with the build's own Web exports. Copies, per picture, today's kind of HDR Web file (stand-in),
the SDR export (stand-in) and the gain-map file into C:/strehl-scratch/impl/d6-gainmap/for-owner/ and writes
index.html: three windows side by side per picture at 1:1, scrolled together, no network references.
"""
import pathlib
import shutil

S = pathlib.Path('C:/strehl-scratch/impl/review-d6b')
O = pathlib.Path('C:/strehl-scratch/impl/d6-gainmap/for-owner')
O.mkdir(parents=True, exist_ok=True)
PICS = [('moth', 'Sunset moth', 1950, 0), ('scarab', 'Green scarab', 1350, 650), ('harl', 'Harlequin beetle', 1600, 550)]
FILES = [('web-hdr.avif', 'today-hdr-web.avif', "Today's Web file (HDR only)"),
         ('web-sdr.avif', 'sdr-export.avif', 'SDR export'),
         ('web-gm.avif', 'gain-map.avif', 'New: one file, SDR plus gain map')]
sections = []
for tag, title, x, y in PICS:
    (O / tag).mkdir(exist_ok=True)
    cells = []
    for src, dst, label in FILES:
        shutil.copyfile(S / 'web' / tag / src, O / tag / dst)
        cells.append(f'<div class="cell"><div class="label">{label}</div>'
                     f'<div class="win" data-x="{x}" data-y="{y}"><img src="{tag}/{dst}" alt="{title}, {label}"></div></div>')
    sections.append(f'<h2>{title}</h2><div class="row">{"".join(cells)}</div>')
html = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>Web file check: today, SDR, gain map</title>
<style>
body { margin: 16px; background: #202020; color: #e0e0e0; font: 15px/1.4 sans-serif; }
.row { display: flex; gap: 8px; }
.cell { display: flex; flex-direction: column; }
.label { padding: 4px 0; }
.win { width: 560px; height: 560px; overflow: scroll; background: #000; }
.win img { display: block; image-rendering: auto; }
p { max-width: 1700px; }
</style></head><body>
<h1>One Web file for SDR and HDR screens: check by eye</h1>
<p>Open this page in Edge or Chrome, at 100 % zoom, on the HDR screen with Windows HDR switched on, then once
with it off. Each row shows the same place three times at full size; scroll any window and the others follow.
On the HDR screen the right-hand picture's glints should look as bright as the left-hand one's, and the rest as
the middle one. With HDR off, the right-hand picture should look exactly like the middle one. In a dark room, also compare the darkest background beside the subject (the harlequin's lower left, the moth's lower edge): the right-hand picture may look darker or blotchier there than the left-hand one. The black ground should stay black in every picture.</p>
<p>Files: Strehl's own Web exports (2546 px, quality 100), all three written by the gain-map build of 2026-12-14 at the owner's Web settings.</p>
""" + '\n'.join(sections) + """
<script>
for (const row of document.querySelectorAll('.row')) {
  const wins = [...row.querySelectorAll('.win')];
  let busy = false;
  for (const w of wins) {
    w.scrollLeft = +w.dataset.x; w.scrollTop = +w.dataset.y;
    w.querySelector('img').addEventListener('load', () => { w.scrollLeft = +w.dataset.x; w.scrollTop = +w.dataset.y; });
    w.addEventListener('scroll', () => {
      if (busy) return; busy = true;
      for (const o of wins) if (o !== w) { o.scrollLeft = w.scrollLeft; o.scrollTop = w.scrollTop; }
      busy = false;
    });
  }
}
</script>
</body></html>
"""
(O / 'index.html').write_text(html, encoding='utf-8')
print(O / 'index.html')
