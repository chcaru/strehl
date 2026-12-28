"""first_look on the three real renders, and on copies of the new one with each fault that was asked for by hand."""
from common import *
import os, shutil
ASK = {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast', 'STREHL_PYRAMID_ONE_EXPOSURE': 'on', 'STREHL_SITE_LIFT_DETAIL': 'whole', 'STREHL_GLINT_LAYER_CONSERVE': '3', 'STREHL_GLINT_LAYER_RING': 'layer', 'STREHL_SITE_HITS': 'reject'}
print(first_look(N, C, asked=ASK), '\n', first_look(C), '\n', first_look(T), flush=True)
src = pathlib.Path(N).parent; d = R / 'out/look'; shutil.rmtree(d, ignore_errors=True); d.mkdir(); os.link(N, d / 'master.tiff') if pathlib.Path(N).drive == d.drive else shutil.copy(N, d)
def t(name, run=None, note=None, log=True, asked=ASK):
    j = json.loads((src / 'run.json').read_text('utf-8')); s = (src / 'master.tiff.made.toml').read_text('utf-8')
    if run: run(j)
    if note: s = note(s)
    (d / 'run.json').write_text(json.dumps(j)); (d / 'master.tiff.made.toml').write_text(s, 'utf-8'); shutil.copy(src / 'render.log', d) if log else (d / 'render.log').unlink(missing_ok=True)
    q = first_look(d, asked=asked); print(f'{name}:', q.sound, q.wrong, q.unknown, q.card, flush=True)
t('as it is'); t('one switch less asked', asked={k: v for k, v in ASK.items() if 'LIFT' not in k}); t('one more asked', asked=ASK | {'STREHL_PYRAMID_PITS': 'two-reads'}); t('another value asked', asked=ASK | {'STREHL_GLINT_LAYER_CONSERVE': '2'})
t('run.json lacks a switch', run=lambda j: j['switches'].pop('STREHL_SITE_LIFT_DETAIL')); t('run.json of another file', run=lambda j: j.update(master='0' * 64)); t('ended with 3', run=lambda j: j.update(exit=3)); t('stopped', run=lambda j: j.update(stopped='by hand')); t('shots changed', run=lambda j: j.update(capture_unchanged=False))
t('the note of another file', note=lambda s: s.replace(first_look(N).sha, '1' * 64)); t('no log', log=False); t('a base switch changed: tiles', run=lambda j: j['switches'].update(STREHL_ALIGN_TILES='all'))
