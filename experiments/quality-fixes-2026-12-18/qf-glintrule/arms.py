"""All arms of all subjects, finished by the merged program on the processor, the rule with the guard on the card as well; and the brief's second and third check.
    python -B arms.py [subject ...]"""
from fin import *

for name in sys.argv[1:] or SUBJECTS:
    (OUT / name).mkdir(parents=True, exist_ok=True)
    with render.held('arms-' + name, 14):
        for a, (whose, sets) in ARMS[name].items():
            v, told = finish(name, whose[name], sets)
            np.save(OUT / name / (slug(a) + '.npy'), v)
            if a == 'rule, guard':
                c, _ = finish(name, whose[name], sets, on='card', tag='card')
                print(name, a, 'card against processor: %d of %d values differ' % ((c != v).sum(), v.size), flush=True)
    for a, f in {'today': R3 / name / 'today.npy', 'rule': R3 / name / 'rule-alone.npy', 'rule, no layer': R3 / name / 'rule-alone-layer-off.npy', REF: R3 / name / 'today-layer-off.npy'}.items():
        if f.exists():
            u, t = arm(name, a), np.load(f)
            print(name, a, 'against round 3\'s array: %d of %d values differ' % ((u != t).sum(), t.size), flush=True)
    for a, f in {'today': 'today', 'today, guard': 'today+guard', REF: 'layer-off'}.items():
        u, t = up(arm(name, a)), np.load(GL / name / (f + '.npy'))
        print(name, a, 'against the glint lane\'s array: %d of %d values differ' % ((u != t).sum(), t.size), u.shape == t.shape, flush=True)
    u, t = arm(name, 'today, guard'), arm(name, 'today')
    print(name, 'must differ, the guard against today: %d values; the rule against today: %d; the rule with the guard against the rule: %d' % ((u != t).sum(), (arm(name, 'rule') != t).sum(), (arm(name, 'rule, guard') != arm(name, 'rule')).sum()), flush=True)
