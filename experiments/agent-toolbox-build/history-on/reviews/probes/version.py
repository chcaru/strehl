"""Relief on the subject through a saved version, and through a crash with an edit that was not saved. The head, the setting on."""
from kit import *
OUT = R / 'tmp' / f'version-{time.time_ns()}'; OUT.mkdir(); st = OUT / 'st'; st.mkdir()
def heal(x, y): return {'center': [x, y], 'radius': [.012, .018], 'source_offset': [.05, .02], 'enabled': True}
run = made(OUT / 'p'); rel = run / 'result.strehl-relief.json'; bare = lambda: rel.exists() and json.loads(rel.read_text('utf-8'))
with Desk(HEAD, run, st, True) as d:
    say('set', d.do('set_relief', strength=.6).get('error') or 'ok'); r = d.snap()['development'] | {'heals': [heal(.4, .45)]}; say('cover', d.do('set_develop', recipe=r).get('error') or 'ok'); time.sleep(2); say('file', bare()); a = d.export('first', 'png'); a = sha(a)
    say('version', d.do('save_edit_version', name='v').get('error') or 'ok'); time.sleep(2); vs = d.snap()['photo_history']['versions']; say('versions', [v.get('name') for v in vs])
    say('off', d.do('set_relief', strength=0.).get('error') or 'ok'); time.sleep(2); say('file', bare())
    for c in ('restore_edit_version',):
        g = d.do(c, id=vs[0]['id']); say(c, g.get('error') or 'ok')
        if not g.get('error'): break
    time.sleep(3); say('file', bare()); b = d.export('second', 'png'); say('the version gives the same picture', not isinstance(b, str) and sha(b) == a)
