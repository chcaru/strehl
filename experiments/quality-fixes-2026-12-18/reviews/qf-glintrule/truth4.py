"""A. Round 3's truth.py, its code unchanged but for: the arrays (lib4), the list of arms, and which arm finds the patches (the second word of the call). The matrix from a plane's light to the picture's is still the one of the dragonfly's shots, as in round 3; `own` takes it from the subject's own shots.
    python -B truth4.py <subject> "<arm>" [own]"""
import lib4, lib3, sys, builtins
from mine import guard
guard(6)
n,a_,*own=sys.argv[1:]; s=open('G:/strehl-work/qf-review-joinblack/r3/truth.py',encoding='utf-8').read(); lib3.R=lib4.R4
k='truth-%s-%s'%(n,lib3.SLUG[a_])
s=s.replace("AR=('today','today, no layer','rule','rule, no layer','round 2')","AR=('today','today, guard','rule','rule, guard','rule, no layer')").replace("from colour import *","from lib4 import *\nfrom matrix4 import matrix").replace("matrix()[0]","matrix(%r)[0]"%(n if own else 'dragonfly'))
s=s.replace("c=R/('truth-%s.npz'%n)","c=R4/('%s.npz')"%k).replace("rule %.0f, rule no layer %.0f, round 2 %.0f","guard %.0f, rule %.0f, rule guard %.0f, found by %.0f").replace("off['today'],off['rule'],off['rule, no layer'],off['round 2']","off['today'],off['today, guard'],off['rule'],off['rule, guard'],off['rule, no layer']").replace("rule no layer %+.0f","found by %+.0f")
s=s.replace("'rule, no layer'","F_").replace("AR=(","F_=%r; AR=("%a_,1).replace("F_)\nV=","F_)\nV=")
s=s.replace("'rule, guard',F_)","'rule, guard','rule, no layer')").replace("AR=('today',","AR=('today',",1)
sys.argv=['truth.py',n]; exec(compile(s,'truth.py','exec'))
