#!/bin/sh
# Lane restore-bright, round 2: renders one after another through the GPU queue (render.py takes a ticket per render).
# usage: queue.sh <exe> <batch> ...
E=$1; shift
RIG=C:/strehl-scratch/impl/rig/caps
B1=$RIG/stack-1796946742382-8919
B2=$RIG/stack-1796947486220-8919
B5=$RIG/stack-1796952361956-8919
B6=$RIG/stack-1796952647213-8919
B7=$RIG/stack-1796952883206-8919
PROD=C:/strehl-scratch/frontier/caps/stack-1796903300319-8919
FLY=D:/StrehlCaptures/stack-1796648455445-2293
SCARAB=D:/StrehlCaptures/stack-1796268703331-23913
E1B=D:/StrehlCaptures/stack-1796817766087-6379
S=C:/strehl-scratch/impl/restore-bright/scripts
O=C:/strehl-scratch/impl/restore-bright/out
L=C:/strehl-scratch/impl/restore-bright/logs/queue.log
r() { tag=$1; shift; cap=$1; shift; kind=$1; shift; python -I $S/render.py "$tag" "$E" "$cap" "$kind" "$@"; echo "$tag exit $? $(date -Is)" >> $L; }
ON=STREHL_RESTORE_REPLAN=on
for s in "$@"; do
  case $s in
    thin) mkdir -p $O/thin; r fly-thin $FLY accept STREHL_RESTORE_THIN=$O/thin/fly.json; r prod-thin $PROD accept STREHL_RESTORE_THIN=$O/thin/prod.json ;;
    off) r prod-off-gpu $PROD accept NOREPORT=1; r prod-off-cpu $PROD accept NOREPORT=1 STREHL_GPU_FOLD=off ;;
    arma) r B5 $B5 pair; r B6 $B6 pair; r B1 $B1 pair ;;
    rb) r B7-rb $B7 pair $ON; r B2-rb $B2 pair $ON; r B5-rb $B5 pair $ON ;;
    rba) r B6-rb $B6 pair $ON; r B1-rb $B1 pair $ON ;;
    on) r prod-on $PROD accept $ON; r fly-on $FLY accept $ON; r scarab-on $SCARAB accept $ON ;;
    fail) r e1b-nofuse-rb $E1B accept STREHL_HIGHLIGHT_FUSION=off $ON ;;
    d3) r B6-thin $B6 pair STREHL_RESTORE_THIN=$O/thin/B6.json; r B6-sp-thin $B6 pair STREHL_RESTORE_REPLAN=spares STREHL_RESTORE_THIN=$O/thin/B6-sp.json ;;
    gw) r B5-win-gw $B5 pair STREHL_PIXEL_SHIFT_OFFSETS=windows-first ;;
    short)r B6-l14-rb $B6 pair LIMIT=14 $ON; r B6-l16-rb $B6 pair LIMIT=16 $ON ;;
  esac
done
echo "queue-done $* $(date -Is)" >> $L
