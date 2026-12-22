"""Light geometry for docs/proposals/2026-12-light-source.md (DERIVED, no measured input).

Camera looks straight down (-z). Subject at the origin. Each source is a flat rectangle that emits
evenly (Lambertian), behind a linear polarising film. Prints, per source pair:
  solid angle, irradiance on an upward facet per unit luminance, evenness over a 36 x 24 mm field,
  and the share of a mirror-like glint that a crossed analyser still lets through.
"""
import numpy as np

def panel(centre, normal, w, h, n=61):
    normal = np.array(normal, float); normal /= np.linalg.norm(normal)
    up = np.array([0, 0, 1.0]); u = np.cross(up, normal); u /= np.linalg.norm(u); v = np.cross(normal, u)
    a = (np.arange(n) + .5) / n - .5
    A, B = np.meshgrid(a * w, a * h)
    P = np.array(centre, float) + A[..., None] * u + B[..., None] * v
    return P.reshape(-1, 3), normal, u, v, w * h / n**2

def irradiance(pans, point, facet=(0, 0, 1.0)):
    f = np.array(facet, float); f /= np.linalg.norm(f)
    E = om = 0
    for P, nrm, *_, dA in pans:
        d = P - point; r2 = (d**2).sum(1); k = d / np.sqrt(r2)[:, None]
        c = np.clip(-(k @ nrm), 0, None); dw = c * dA / r2
        om += dw.sum(); E += (dw * np.clip(k @ f, 0, None)).sum()
    return E, om

def fresnel(ci, n=1.56):
    si = np.sqrt(1 - ci**2); ct = np.sqrt(1 - (si / n)**2)
    return (ci - n * ct) / (ci + n * ct), (n * ci - ct) / (n * ci + ct)

def leak(pan, mirror=False):
    """Crossed over parallel for glints from every part of the panel, best film angle, best analyser."""
    P, nrm, u, v, dA = pan
    k = -P / np.linalg.norm(P, axis=1)[:, None]          # light travels to the origin
    dw = np.clip(k @ nrm, 0, None) * dA / (P**2).sum(1)
    out = np.array([0, 0, 1.0])
    best = (9, None)
    for ang in np.radians(np.arange(0, 180, 3)):
        absorb = -np.sin(ang) * u + np.cos(ang) * v      # absorbing axis in the film
        E = np.cross(k, absorb); E /= np.linalg.norm(E, axis=1)[:, None]
        h = out - k; h /= np.linalg.norm(h, axis=1)[:, None]
        ci = np.abs((k * h).sum(1))
        s = np.cross(k, h); s /= np.linalg.norm(s, axis=1)[:, None]
        pi = np.cross(s, k); po = np.cross(s, np.broadcast_to(out, k.shape))
        rs, rp = fresnel(ci) if not mirror else (-np.ones_like(ci), np.ones_like(ci))
        Eo = (rs * (E * s).sum(1))[:, None] * s + (rp * (E * pi).sum(1))[:, None] * po
        J = np.einsum('i,ij,ik->jk', dw, Eo[:, :2], Eo[:, :2])
        w = np.linalg.eigvalsh(J)
        if w[0] / w[1] < best[0]: best = (w[0] / w[1], np.degrees(ang))
    return best

def two(cx, cz, w, h, tilt_to_origin):
    c = np.array([cx, 0, cz]); ps = []
    for s in (1, -1):
        C = c * [s, 1, 1]
        ps.append(panel(C, -C if tilt_to_origin else (-s, 0, 0), w, h))
    return ps

cases = {
    'today: 20 mm bright patch at 90 mm, 45 deg': two(.0636, .0636, .02, .02, True),
    'today: 50 mm film evenly lit, 90 mm, 45 deg': two(.0636, .0636, .05, .05, True),
    'wall panels 380 x 300 at 190 mm (centre 100 up)': two(.19, .10, .38, .30, False),
    '300 mm panels at 200 mm, 45 deg': two(.1414, .1414, .30, .30, True),
    '600 mm softboxes at 350 mm, 45 deg': two(.2475, .2475, .60, .60, True),
}
for name, ps in cases.items():
    E0, om = irradiance(ps, np.zeros(3))
    field = [irradiance(ps, np.array([x, y, 0]))[0] for x in (-.018, 0, .018) for y in (-.012, 0, .012)]
    one = [irradiance(ps[:1], np.array([x, 0, 0]))[0] for x in (-.018, .018)]
    l1, a1 = leak(ps[0]); l2, a2 = leak(ps[0], True)
    print(f"{name}\n  solid angle {om:.3f} sr ({om/(2*np.pi)*100:.1f} % of the hemisphere); E/L {E0:.3f}; E/(L*sr) {E0/om:.2f}")
    print(f"  field 36x24 mm: min/max {min(field)/max(field):.3f}; one side only {min(one)/max(one):.2f}")
    print(f"  glint leak crossed/parallel: glossy {l1:.4f} ({-np.log2(l1+1e-9):.1f} stops), mirror {l2:.4f}")

# Clear of the lens: front at z = 94 mm, radius 45 mm; light within 25.6 deg of the axis is blocked.
def aimed(dist, elev_deg, w, h):
    e = np.radians(elev_deg); return two(dist*np.cos(e), dist*np.sin(e), w, h, True)
for name, ps in {'300 x 200 panels at 200 mm, 35 deg up (clear of the lens)': aimed(.20, 35, .30, .20),
                 '200 x 150 panels at 150 mm, 35 deg up': aimed(.15, 35, .20, .15)}.items():
    E0, om = irradiance(ps, np.zeros(3)); A = {'3': .06, '2': .03}[name[0]]
    top = max(np.degrees(np.arctan2(p[:,2], np.hypot(p[:,0],p[:,1]))).max() for p,*_ in ps)
    field = [irradiance(ps, np.array([x, y, 0]))[0] for x in (-.018, 0, .018) for y in (-.012, 0, .012)]
    l1,_ = leak(ps[0]); l2,_ = leak(ps[0], True)
    print(f"{name}\n  highest ray {top:.0f} deg up (limit 64); {om:.2f} sr ({om/(2*np.pi)*100:.0f} % of hemisphere); E/L {E0:.3f}; field {min(field)/max(field):.3f}; leak {l1:.4f} / {l2:.4f}")
    for lm in (17900, 20000, 40000):
        for eff in (.05, .095, .15):   # share of the lamp's light that leaves the polariser towards the subject
            L = lm*eff/(np.pi*A); print(f"    {lm} lm a side, {eff*100:.1f} % through: {L*E0:7.0f} lx, {np.log2(L*E0/1400):+.1f} stops on 1,400 lx")
