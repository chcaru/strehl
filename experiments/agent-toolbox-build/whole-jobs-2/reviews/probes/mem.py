import sys,psutil,time; sys.path.insert(0,'C:/strehl-scratch/impl/wt/tb-review-wholejobs2/scripts/bench'); import pace
print(time.strftime('%H:%M:%S'),'room %.1f of %.1f free %.1f'%(*pace.room(),pace.available()), end=' ')
import collections; c=collections.Counter()
for p in psutil.process_iter(['name']):
    try: c[p.info['name']]+=p.memory_info().private/2**30
    except psutil.Error: pass
print([(n,round(v,1)) for n,v in c.most_common(7)])
