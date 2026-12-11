#!/bin/sh
# Lane restore-bright: renders one after another through the GPU queue (render.py takes a ticket per render).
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
L=C:/strehl-scratch/impl/restore-bright/logs/queue.log
r() { tag=$1; shift; cap=$1; shift; kind=$1; shift; python -I $S/render.py "$tag" "$E" "$cap" "$kind" "$@"; echo "$tag exit $? $(date -Is)" >> $L; }
ON=STREHL_RESTORE_REPLAN=on
for s in "$@"; do
  case $s in
    diag) r B7 $B7 pair; r B7-rb $B7 pair $ON; r B2 $B2 pair; r B2-rb $B2 pair $ON ;;
    rb) r B7-rb $B7 pair $ON; r B2-rb $B2 pair $ON; r B5-rb $B5 pair $ON ;;
    arma)r B5 $B5 pair; r B6 $B6 pair; r B1 $B1 pair; r B5-rb $B5 pair $ON ;;
    offgpu) r prod-off-gpu $PROD accept NOREPORT=1; r fly-off-gpu $FLY accept NOREPORT=1; r scarab-off-gpu $SCARAB accept NOREPORT=1 ;;
    offcpu) r prod-off-cpu $PROD accept NOREPORT=1 STREHL_GPU_FOLD=off; r fly-off-cpu $FLY accept NOREPORT=1 STREHL_GPU_FOLD=off; r scarab-off-cpu $SCARAB accept NOREPORT=1 STREHL_GPU_FOLD=off ;;
    on) r prod-on $PROD accept $ON; r fly-on $FLY accept $ON; r scarab-on $SCARAB accept $ON ;;
    ctl) for b in B5 B6 B1; do eval c=\$$b; for f in 25 10; do r $b-sp$f $c pair STREHL_RESTORE_REPLAN=spares STREHL_RESTORE_SPARE_SHARE=0.$f; done; done ;;
    on10) r B7-rb10 $B7 pair $ON STREHL_RESTORE_SPARE_SHARE=0.10; r B2-rb10 $B2 pair $ON STREHL_RESTORE_SPARE_SHARE=0.10 ;;
    fail)r e1b-nofuse $E1B accept STREHL_HIGHLIGHT_FUSION=off; r e1b-nofuse-rb $E1B accept STREHL_HIGHLIGHT_FUSION=off $ON ;;
  esac
done
echo "queue-done $* $(date -Is)" >> $L
