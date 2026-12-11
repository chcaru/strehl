#!/bin/sh
# Lane pair: fold-free reductions (the audit's measure_stack.py, still.py's unit) of every stack the pair uses.
# Capture folders are read only; RAWs are restored into AUDIT_SCRATCH and deleted after decoding.
AUD=C:/strehl-scratch/impl/wt/pair/experiments/audit-2026-12-08/capture
RIG=C:/strehl-scratch/impl/rig/caps
FR=C:/strehl-scratch/frontier/caps
M=C:/strehl-scratch/impl/pair/m
export AUDIT_SCRATCH=C:/strehl-scratch/impl/pair/audit
cd $AUD
r() { echo "== $1 $(date +%H:%M:%S)"; python measure_stack.py "$2" "$M/$1" --workers 6; echo "exit $? $1"; }
r B5 $RIG/stack-1796952361956-8919
r B6 $RIG/stack-1796952647213-8919
r B7 $RIG/stack-1796952883206-8919
r B2 $RIG/stack-1796947486220-8919
r B1 $RIG/stack-1796946742382-8919
r B3 $RIG/stack-1796950545381-8919
r B4 $RIG/stack-1796951535639-8919
r dense-f8.0 $FR/stack-1796900092655-8919
r dense-f8.1 $FR/stack-1796900324430-8919
r dense-f8.2 $FR/stack-1796900554801-8919
r dense-f8.3 $FR/stack-1796900787786-8919
r dense-f8-quarter.0 $FR/stack-1796902552798-8919
r dense-f8-quarter.1 $FR/stack-1796902703764-8919
r dense-f8-quarter.2 $FR/stack-1796902857428-8919
r dense-f8-quarter.3 $FR/stack-1796903010179-8919
echo reduce-done $(date +%H:%M:%S)
