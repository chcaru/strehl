"""Flash against LED in the same panels (DERIVED)."""
LED=17900   # lm, UL150II bare: 5,700 lx at 1 m x pi (even over a hemisphere)
for eff in (30,40,50):
    pop=400*eff; e=pop/LED
    print(f"tube {eff} lm/W: a full 400 Ws pop = {pop} lm s = {e:.2f} s of the LED")
    for lx in (5366,10195,16098):
        need=[1400*t/(lx*e) for t in (6,25)]
        print(f"   LED pair gives {lx} lx: full pops per head for the 6 s dose {need[0]:.2f}, for the 25 s dose {need[1]:.2f}")
print("GN 72 check: lx s at 1 m =", 250*72**2/100, "; LED with reflector 71,700 lx =>", 250*72**2/100/71700, "s")
