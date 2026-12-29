"""The one act where nobody can look: render._mark, handed a folder that is not what it was. Made folders alone."""
from base import *
import tempfile, _winapi
TOP = Path(tempfile.mkdtemp(prefix='marked-')); RM = shutil.rmtree; n = [0]
UNSEEN = mock.patch.object(closed, 'refuse', lambda p: (_ for _ in ()).throw(closed.Unseen(f'{p} cannot be looked at now')))
def look(d): return {str(p.relative_to(d)): p.read_bytes()[:30] for p in d.rglob('*') if p.is_file()}
def case(what, change, late=None):
    n[0] += 1; d = TOP / str(n[0]); one = d / 'one'; one.mkdir(parents=True); (one / 'made-0.ARW').write_bytes(b'shot'); part = d / 'render.part-1'; part.mkdir()
    (part / render.BEGUN).write_text('{"mine": 1}'); (part / 'master.tiff').write_bytes(b'm'); begun = os.stat(part / render.BEGUN)
    change(d, one, part); before = look(d)
    real = os.rename
    def rename(a, b):
        if late and str(b).endswith(render.ENDED): late(d, one, part)
        return real(a, b)
    try:
        with UNSEEN, mock.patch.object(render.os, 'rename', rename): render._mark(part, begun, {}, bool); how = 'named'
    except BaseException as why: how = type(why).__name__ + ' ' + str(why)[:60].replace(str(TOP), '')
    after = look(d); say(what, '|', how, '| gone:', sorted(before.keys() - after), '| new:', sorted(after.keys() - before), '| the shot:', after.get('one\\made-0.ARW'))
def to(at, target): RM(at); _winapi.CreateJunction(str(target), str(at))
def linked(d, one, part): os.link(part / render.BEGUN, one / render.BEGUN); to(part, one)
def other(d, one, part): (one / render.BEGUN).write_text('{"mine": 1}'); to(part, one)
def copied(d, one, part): shutil.copy2(part / render.BEGUN, d / 'c'); os.remove(part / render.BEGUN); os.replace(d / 'c', part / render.BEGUN)
case('as it should be', lambda *_: None)
case("the folder is a link to shots, where another's file of that name lies", other)
case('the folder is a link to shots, and its file has a second name there', linked)
case('the file is a copy with the same words and times', copied)
case('the file itself went among the shots, and the folder is a link to them', lambda d, o, p: (os.replace(p / render.BEGUN, o / render.BEGUN), to(p, o)))
case('shots came into the folder', lambda d, o, p: (p / 'made-7.ARW').write_bytes(b'late'))
case('the file is gone', lambda d, o, p: os.remove(p / render.BEGUN))
case('it was written anew in place', lambda d, o, p: (p / render.BEGUN).write_text('other words'))
case("another's ended.json lies there", lambda d, o, p: (p / render.ENDED).write_text('another'))
case("the folder becomes a link to shots with another's file, after the look", lambda *_: None, other)
case("the folder becomes a link to shots with no such file, after the look", lambda *_: None, lambda d, o, p: to(p, o))
f = TOP / 'x'; seen = {}; again = 0
for k in range(20000):
    f.write_text('x'); i = os.stat(f).st_ino; again += i in seen; seen[i] = k; os.remove(f)
say('20000 files made and deleted by one name: numbers seen twice', again, '| the disk is', shutil.disk_usage(TOP).total // 10**9, 'GB')
