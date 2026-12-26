# the job inside the slot
. /g/strehl-work/tb-review-p2b/env.sh
unset STREHL_CACHE_DIR; L=$R/w6; cd $WT/crates/strehl-gpu; Q=/c/strehl-scratch/impl/locks/quiet.flag
go() { n=$1; shift; [ -e $Q ] && { echo "quiet flag: stopped before $n"; exit 75; }; timeout 100 "$@" --include-ignored --nocapture --test-threads 1 > $L/$n.txt 2>&1; echo "$n exit $? $(grep -aE 'rounds|review:|^test result' $L/$n.txt | cut -c1-230 | tr '\n' '|')"; }
PROBE_NOMEND=1 go nomend-stress $L/lib-planted.exe a_slice_that_ends
PROBE_BARE=1 go bare-remap $L/lib-planted.exe a_re_map_that_went
PROBE_BARE=1 go bare-maps $L/lib-planted.exe maps_that_went
PROBE_BARE=1 go bare-faults $L/faults-planted.exe a_callback_lost
go now-remap $L/lib-planted.exe a_re_map_that_went
go now-maps $L/lib-planted.exe maps_that_went
go now-faults $L/faults-planted.exe a_callback_lost
for k in 1 2 3 4; do go late-$k $L/lib-planted.exe a_read_back_beside; done
