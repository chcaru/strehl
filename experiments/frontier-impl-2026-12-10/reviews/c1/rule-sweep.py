import math
sh=[0.25,0.3,0.4,0.5,0.6,0.8,1.0,1.3,1.6,2.0,2.5,3.2,4.0]
def duty(t): return 4*t/max(4*t+3.12,4.6)
def choose(kept,L=4.0,S=0.5):
    q={t:(kept**(t/(L-S)))*duty(t) for t in sh}
    b=max(q.values()); c=min(t for t in sh if q[t]>=b*0.97); return c,q
for loss in [0.0,0.02,0.04,0.05,0.06,0.08,0.10,0.15,0.2,0.3,0.4]:
    c,q=choose(1-loss); print(f"loss@4s {loss:.2f}: chosen {c} s, Q(c)/Q(1s)={q[c]/q[1.0]:.3f}, kept at chosen {(1-loss)**(c/3.5):.3f}")
# blur that a B2 power loss implies, and B3 loss
for loss in [0.025,0.05,0.07]:
    s2=-math.log(1-loss)/(4*math.pi**2*0.22**2)
    for f in [0.3,0.4]:
        print(f"B2 loss {loss}: s={math.sqrt(s2):.3f}px, power kept at {f} c/px {math.exp(-4*math.pi**2*s2*f*f):.3f}, amplitude {math.exp(-2*math.pi**2*s2*f*f):.3f}")
# Highlight rungs' time (every 2nd plane, at least the 4.6 s group floor each), not in the rule's d(T)
def d2(t,extra): return 4*t/(max(4*t+3.12,4.6)+extra)
for extra in [0,2.3,4.6]:
    print(f"rung time per plane {extra} s: 3.2 s over 1 s {d2(3.2,extra)/d2(1,extra):.2f}, 4 s over 1 s {d2(4,extra)/d2(1,extra):.2f}")
# The calibration at the 4 s cap: 25 cluster + 12 spread long frames, 12 short; a single RAW takes T + 1.6 s
print(f"extra at 4 s against 1.3 s: {37*(4-1.3):.1f} s; survey at 4 s {37*(4+1.6)+12*(4/32+1.6):.0f} s without moves (limit 360 s + warm-up)")
# The step's half-step loss at the finest band (coherent width about 44 units at this focus)
for step in [9,14,20]:
    print(f"step {step}: amplitude at half a step {math.exp(-((step/2)/44)**2/2):.3f}")
