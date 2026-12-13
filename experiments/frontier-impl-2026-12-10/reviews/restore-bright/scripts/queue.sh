#!/bin/sh
# Reviewer of restore-bright: renders one after another (render.py takes a ticket per render).
# usage: queue.sh <exe> <batch> ...
E=$1; shift
RIG=C:/strehl-scratch/impl/rig/caps
B1=$RIG/stack-1796946742382-8919
B2=$RIG/stack-1796947486220-8919
B5=$RIG/stack-1796952361956-8919
B6=$RIG/stack-1796952647213-8919
B7=$RIG/stack-1796952883206-8919
PROD=C:/strehl-scratch/frontier/caps/stack-1796903300319-8919
E1B=D:/StrehlCaptures/stack-1796817766087-6379
S=C:/strehl-scratch/impl/review-restore/scripts
L=C:/strehl-scratch/impl/review-restore/logs/queue.log
r() { tag=$1; shift; cap=$1; shift; kind=$1; shift; python -I $S/render.py "$tag" "$E" "$cap" "$kind" "$@"; echo "$tag exit $? $(date -Is)" >> $L; }
ON=STREHL_RESTORE_REPLAN=on
NR=STREHL_OPTICAL_RESTORE=off
for s in "$@"; do
  case $s in
    off) r prod-off-cpu $PROD accept STREHL_GPU_FOLD=off ;;
    main) r B6 $B6 pair; r B7-rb $B7 pair $ON REPORT=1; r B7 $B7 pair; r B6-nr $B6 pair $NR; r B7-nr $B7 pair $NR ;;
    spares) r B5 $B5 pair; r B5-sp10 $B5 pair STREHL_RESTORE_REPLAN=spares; r B6-sp10 $B6 pair STREHL_RESTORE_REPLAN=spares ;;
    poor) r B6-l32 $B6 pair LIMIT=32 REPORT=1; r B6-l32-rb $B6 pair LIMIT=32 $ON REPORT=1 ;;
    poor8) r B6-l8 $B6 pair LIMIT=8 REPORT=1; r B6-l8-rb $B6 pair LIMIT=8 $ON REPORT=1; r B6-l10 $B6 pair LIMIT=10 REPORT=1; r B6-l10-rb $B6 pair LIMIT=10 $ON REPORT=1 ;;
    null) r B1 $B1 pair; r B2-rb $B2 pair $ON ;;
    lscan) r B6-l12 $B6 pair LIMIT=12 REPORT=1; r B6-l14 $B6 pair LIMIT=14 REPORT=1; r B6-l16 $B6 pair LIMIT=16 REPORT=1 ;;
    safe) r B7-rb01 $B7 pair $ON STREHL_RESTORE_SPARE_SHARE=0.01 REPORT=1; r e1b-nofuse-rb $E1B accept STREHL_HIGHLIGHT_FUSION=off $ON REPORT=1 ;;
    lscanrb) r B6-l14-rb $B6 pair LIMIT=14 $ON REPORT=1; r B6-l16-rb $B6 pair LIMIT=16 $ON REPORT=1 ;;
    f20) r B7-rb20 $B7 pair $ON STREHL_RESTORE_SPARE_SHARE=0.20 REPORT=1 ;;
    poor2) r B6-l24 $B6 pair LIMIT=24 REPORT=1; r B6-l24-rb $B6 pair LIMIT=24 $ON REPORT=1 ;;
  esac
done
echo "queue-done $* $(date -Is)" >> $L
