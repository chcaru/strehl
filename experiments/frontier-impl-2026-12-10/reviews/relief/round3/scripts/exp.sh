# Off-identity on the weevil: base against the frozen head at 0, then the control at 0.05; and the 100 % view check.
B=/c/strehl-scratch/impl/relief/r3/bin
P=/c/strehl-scratch/impl/relief/photos/weevil
O=/c/strehl-scratch/impl/review-relief/r3/out
mkdir -p $O/base $O/head $O/ctl $O/view
STREHL_GAIN_MAP=on $B/relief-exports-base.exe $P/master.tiff $P/result.strehl-edits.json $O/base 0 > $O/base.log 2>&1; echo "base $?"
STREHL_GAIN_MAP=on $B/relief-exports.exe $P/master.tiff $P/result.strehl-edits.json $O/head 0 > $O/head.log 2>&1; echo "head $?"
STREHL_GAIN_MAP=on $B/relief-exports.exe $P/master.tiff $P/result.strehl-edits.json $O/ctl 0.05 > $O/ctl.log 2>&1; echo "ctl $?"
REVIEW_REGION=5888,2560,7936,4608 $B/relief-dump.exe $P/master.tiff $P/result.strehl-edits.json $O/view view,sdr 1 1.25 > $O/view.log 2>&1; echo "view $?"
for f in $O/base/*; do n=$(basename $f); a=$(sha256sum < $f | cut -c1-16); b=$(sha256sum < $O/head/$n | cut -c1-16); c=$(sha256sum < $O/ctl/$n | cut -c1-16); echo "$n base=head:$([ $a = $b ] && echo yes || echo NO) ctl-differs:$([ $a != $c ] && echo yes || echo no)"; done
