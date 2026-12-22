L=/c/strehl-scratch/impl/locks; H=C:/strehl-scratch/impl/qf-javanica; R=C:/strehl-scratch/impl/rig/caps/javanica
T="$L/queue/$(date -u +%Y%m%dT%H%M%SZ)-qf-javanica.txt"; echo "qf-javanica armcheck" > "$T"
until [ "$(ls $L/queue | sort | head -1)" = "$(basename "$T")" ] && [ ! -e $L/quiet.flag ] && mkdir $L/gpu.lock 2>/dev/null; do sleep 5; done
trap 'rm -rf $L/gpu.lock' EXIT; echo "qf-javanica armcheck $(date +%H:%M:%S)" > $L/gpu.lock/owner.txt; rm "$T"
mkdir -p $H/probe
for a in A:stack-1797966867078-651 B:stack-1797968031987-651; do n=${a%%:*}; f=${a#*:}
 env LOCALAPPDATA=$H/probe STREHL_CACHE_DIR=$H/probe STREHL_WARPMAP=$H/probe/w-$n.txt STREHL_PIXEL_SHIFT=remosaic STREHL_GPU_FOLD=off RAYON_NUM_THREADS=8 $H/bin/strehl-cli.exe pixel-shift $R/$f --json $H/look/arm-$n.json > $H/look/arm-$n.txt 2>&1; echo "$n exit $?"; done
cd /c/strehl-scratch/impl/wt/qf-javanica/experiments/quality-fixes-2026-12-18/qf-javanica
python -B - <<'P'
import look,analyse,json
R='C:/strehl-scratch/impl/rig/caps/javanica/'; reg=None; out={}
for n,f in (('A','stack-1797966867078-651'),('B','stack-1797968031987-651'),('P1','stack-1797937805213-651')):
    gs=[g for g in look.groups(R+f) if g['tier']=='base']
    if n=='P1': gs=gs[67:77]
    for g in gs:
        lv=[]; pin=[]
        for p in g['files']:
            i,b,pt,d=look.decode(p); c=analyse.over_black(i,b,pt); reg=reg or analyse.pick_regions(i,c)
            lv.append(round(float(analyse.level(c,i,reg['lit'])),1)); pin.append(int((i>=look.WHITE-2).sum()))
        out.setdefault(n,[]).append({'plane':g['ordinal']+1,'seconds':g['seconds'],'watts':g['watts'],'lit':lv,'pinned':pin}); print(n,g['ordinal']+1,g['watts'],lv,pin)
json.dump(out,open('C:/strehl-scratch/impl/qf-javanica/look/arms-light.json','w'),indent=1)
P
echo done
