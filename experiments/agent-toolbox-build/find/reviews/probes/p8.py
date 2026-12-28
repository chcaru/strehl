from lib import *
S = {'third': rows(P / 'set-3.txt'), 'fourth': rows(P / 'set-4.txt'), 'none': rows(P / 'none-3.txt') + rows(P / 'none-4.txt')}
a = asker()
def judge(rs):
    t = dict(found=0, call=0, none=0, told=0, sure=0, sure_wrong=0, guess=0, guess_right=0)
    for q, c in rs:
        how, about, calls = A.read(a.ask(q)); best = [n for k, (s, n) in enumerate(calls[:5]) if s >= calls[0][0] * (.35 if k < 3 else .6)]; fits = how in ('sure', 'doubt')
        if c: t['call'] += 1; t['found'] += fits and bool(set(best[:3]) & set(c)); t['sure'] += how == 'sure'; t['sure_wrong'] += how == 'sure' and best[0] not in c; t['guess'] += how == 'doubt'; t['guess_right'] += how == 'doubt' and best[0] in c
        else: t['none'] += 1; t['told'] += not fits; t['sure_claim'] = t.get('sure_claim', 0) + (how == 'sure')
    return t
for w, d, b in ((.7, .4, .9), (.85, .4, .9), (.7, .3, .9), (.7, .35, .95), (.7, .4, .8), (.7, .4, .7)):
    A.AS_WELL, A.DOUBT, A.BESIDE = w, d, b; print('AS_WELL', w, 'DOUBT', d, 'BESIDE', b); [print('   ', k, judge(r)) for k, r in S.items()]
A.AS_WELL, A.DOUBT, A.BESIDE = .7, .4, .9
for q in ('draw me how the focus moves along that hair sticking out at the camera, from first photo to last, all in one picture', 'do I have to hang on to the camera files after this', 'which bugs have I done so far?', 'windw', 'that setting I tried on the corner looks great, now do the whole beetle that way'): print(q[:60], [(round(s, 2), n) for s, n in a.ask(q)[:5]])
