import json,glob,statistics as st,sys
def f(x): return float('nan') if x is None else x
def summ(name, files, blockmean=False):
    rows=[]
    for fn in files:
        d=json.load(open(fn)); p=d['probe']
        rows.append(dict(f=fn.replace('\\','/').split('/')[-1], kept=p['kept'], err=p['kept_err'], se=p['kept_se'], s2=p['blur_s2'], s2e=p['blur_s2_err'], flat=f(p['flat']), flate=f(p['flat_err']), inc=p['inconclusive'], why=p['reasons'], lv=p['levels'], nm=p['noise_model'], iso=(d.get('long_iso'),d.get('short_iso')), b=p['blur_px'], lo=p['blur_px_lo'], hi=p['blur_px_hi'], tiles=p['tiles'], unc=p['kept_uncorrected']))
    n=len(rows)
    for b in (0,1):
        vals=[r['kept'][b] for r in rows]; ref=st.mean(vals) if blockmean else 1.0
        z=[(r['kept'][b]-ref)/r['err'][b] for r in rows]; zse=[(r['kept'][b]-ref)/max(r['se'][b],1e-9) for r in rows]
        print(f"{name} B{b+1}: n {n} mean {st.mean(vals):.4f} sd {st.pstdev(vals):.4f} median err {st.median([r['err'][b] for r in rows]):.4f} (kept_se {st.median([r['se'][b] for r in rows]):.4f}); within 2 err {sum(abs(x)<=2 for x in z)}/{n} max|z| {max(abs(x) for x in z):.1f}; within 2 kept_se {sum(abs(x)<=2 for x in zse)}/{n}")
    ref=st.mean([r['s2'] for r in rows]) if blockmean else 0.0
    zs=[(r['s2']-ref)/r['s2e'] for r in rows]
    offs=[l['offset_dn'] for r in rows for l in r['lv'] if l['used']]
    print(f"{name} s2: within 2 err {sum(abs(x)<=2 for x in zs)}/{n}; blur resolved in {sum(1 for r in rows if r['s2']-2*r['s2e']>0)}; inconclusive {sum(r['inc'] for r in rows)}; noise model {sum(r['nm'] for r in rows)}/{n}; offset applied {sum(any(l['used'] for l in r['lv']) for r in rows)}/{n} range {min(offs) if offs else float('nan'):+.2f}..{max(offs) if offs else float('nan'):+.2f} DN; isos {set(r['iso'] for r in rows)}; tiles {min(r['tiles'] for r in rows)}-{max(r['tiles'] for r in rows)}")
    for r in rows:
        if r['inc'] or r['s2']-2*r['s2e']>0:
            print('   ', r['f'], 'kept %.3f %.3f (unc %.3f %.3f)'%(*r['kept'],*r['unc']), 'blur %.3f [%.3f..%.3f]'%(r['b'],r['lo'],r['hi']), 'flat %+.4f+-%.4f'%(r['flat'],r['flate']), 'INCONCLUSIVE: '+'; '.join(r['why'])[:160] if r['inc'] else '')
for name,pat,bm in [('C-hold long vs next long (3.2 s ISO 100)','out/ll-*.json',False),('C-hold short vs next short (0.4 s ISO 800)','out/ss-*.json',False),('C-hold long i vs short i+1 (spec design; about the mean)','out/lx-*.json',True),('D-product base 2 s vs highlight 1/5 s, same plane, same ISO (about the mean)','out/dp-*.json',True)]:
    summ(name, sorted(glob.glob(pat)), bm); print()
