"""Third look: main e5c4661d1 and dd47e97d3 in the kept windows, and against the older main 6fb285dc6 of the second look: python -B win3.py"""
import sys, glob, re
src = open('G:/strehl-work/tb-review-engine-recipe/win.py').read(); B = 'G:/strehl-work/tb-review-engine-recipe/bin/'
def under(exe, tag, what):
    sys.argv = ['win.py', exe, tag, what]; exec(src, globals())
exe = {'main4': glob.glob(B + 'strehl-main-e5c4661d1-*.exe')[0], 'new4': glob.glob(B + 'strehl-dd47e97d3-*.exe')[0]}
for tag in exe:
    for what in ('off', 'off2'): under(exe[tag], tag, what)
main, new, old = (json.loads((G/f'out/{t}.json').read_text()) for t in ('main4', 'new4', 'main3'))
bare = lambda v: re.sub(r'\d+\.\d s|finish-\w+|\d+ ms', '~', v[2][v[2].find('Error'):]) if v[0] == 'REFUSED' else v[:2]
pics = [k for k in main if main[k][0] != 'REFUSED']
print('rows', len(main), 'pictures', len(pics), '| head = main:', all(bare(new[k]) == bare(main[k]) for k in main), '| main = older main:', all(bare(old[k]) == bare(main[k]) for k in main), '| card = processor:', all(new[k][:2] == new[k.replace('card', 'processor')][:2] for k in pics if k.endswith('card')))
