"""arms(finished=True) and finish(without='restoration') on a real window that has its numbers; and one arm on the processor."""
from rev import *
import bench, json
from bench import arms, drawing, price, finish, fold, render
w = opened('scarab-2'); more = dict(filled_by=w.build)
sets = {'today': {}, 'unsharpened': {'without': 'restoration'}, 'no glint layer': {'STREHL_GLINT_LAYER': 'off'}, 'whole': {'STREHL_SITE_LIFT_DETAIL': 'whole'},
        'near': {'planes': range(60, 100)}, 'near, unsharpened': {'planes': range(60, 100), 'without': 'restoration'}, 'no clamp': {'without': 'clamp'}}
a = arms(w, sets, finished=True, **more); print(a)
b = arms(w, sets, finished=True, **more); print('again: made', b.made, all(np.array_equal(a[k].light, b[k].light) for k in a), 'merges', all(np.array_equal(a[k].merge, b[k].merge) for k in a))
with render.held('review: finish beside', need=14):
    f = finish(w, without='restoration', **more); g = finish(w, **more)
print('finish(without=) = the arm:', np.array_equal(f.light, a['unsharpened'].light), '| today', np.array_equal(g.light, a['today'].light), '| words:', f._made_from)
m = arms(w, {'today': {}}, **more); print('merge in the finished arm = the plain arm', np.array_equal(m['today'].light, a['today'].merge))
print(drawing(w, a)); print(price(w, a['today'], a)); print(price(w, a['today'], a['unsharpened']))
w.about  # the numbers of another picture, handed in, with the restoration off: what the words say of it
with render.held('review: measured handed in', need=14):
    h = finish(w, without='restoration', measured=KEPT / NAME['scarab-3'] / 'finish.json', **more); k = finish(w, measured=KEPT / NAME['scarab-3'] / 'finish.json', **more)
print('measured= and without=:', h._made_from); print('measured= alone      :', k._made_from)
v = opened('scarab-1'); mo = dict(filled_by=v.build, camera='ILCE-7CR:100'); c = arms(v, {'today': {}}, **mo); p = arms(v, {'today': {}}, on='processor', **mo)
print('processor: made', p.made, 'most apart from the card', float(np.abs(p['today'].light - c['today'].light).max()))
