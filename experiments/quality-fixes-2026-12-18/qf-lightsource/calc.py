"""Exposure, time and flash arithmetic (DERIVED). Run: python calc.py"""
import math
pi=math.pi
def plane(t,shots=4): return max(t+.55,.83)*shots+1.0
def hl(t): return 4*t+4.1+.7
print("Check: 107 planes 6 s + 54 groups 0.6 s:", round((107*plane(6)+54*hl(.6))/60,1),"min (measured 56.5 to 57.3)")
print("\nCapture time, 107 planes; highlight groups a tenth of the base on 54 planes")
for name,stops,dose in [("today 6 s",0,6),("today, full ask 25 s",0,25),
      ("+2 stops, full ask",2,25),("+3 stops, full ask",3,25),("+4 stops, full ask",4,25),
      ("+3 stops, 6 s dose",3,6),("flash 1/8 s, shortest",None,None),("flash, 1 s interval",None,None)]:
    if stops is None:
        p=plane(.125) if "shortest" in name else 4*(1.125)+1.0
        print(f"{name:26s} plane {p:5.1f} s  base only {107*p/60:5.1f} min  321 planes {321*p/60:6.1f}")
        continue
    t=dose/2**stops; h=max(t/10,1/60)
    b=107*plane(t)/60; g=54*hl(h)/60
    print(f"{name:26s} t {t:5.2f} s plane {plane(t):6.1f} s  base {b:6.1f}  with groups {b+g:6.1f} min  321 planes with groups {3*(b+g):6.1f} min  holds(90) {math.ceil(3*(b+g)/90)}")
print("\nPresent illuminance at the subject")
lm=600*2*4.5**2/9**2
for tf,d in ((.45,.09),(.6,.07),(.35,.12)):
    F=lm/2*tf*.40; print(f"  lamp side: {lm:.0f} lm in two guides, film {tf}, polariser .40, d {d*1e3:.0f} mm: {2*F/(pi*d*d)*math.cos(pi/4):.0f} lx")
# sensor side: weevil green median 770 e-/s; saturation 37000 e- (14848 DN x 0.4 is per e: 0.400 DN/e -> 37120 e-)
Hsat=78/100; 
for R in (.05,.10):
    H=770/37120*Hsat; E=H*4*15.1**2/(R*.9*.47*.5); print(f"  sensor side: H {H*1e3:.1f} mlx, body reflectance {R:.2f}: {E:.0f} lx")
