G=G:/strehl-work/qf-review-glintlines; cd C:/strehl-scratch/impl/wt/qf-review-glintlines/crates/strehl-cli
export STREHL_CAPTURES=$G/no-such STREHL_FOURSHOT_CAPTURES=$G/no-such LOCALAPPDATA=$G/local TEMP=$G/temp TMP=$G/temp
$G/bin/test-attack.exe glint_spare --nocapture --test-threads 1 > $G/log/r2-attack.log 2>&1; echo "EXIT attack $?" >> $G/log/r2-attack.log
[ -s $G/bin/test-noalone.exe ] && { $G/bin/test-noalone.exe glint_spare::tests::attack --nocapture --test-threads 1 > $G/log/r2-noalone.log 2>&1; echo "EXIT noalone $?" >> $G/log/r2-noalone.log; }
exit 0
