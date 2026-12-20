#!/usr/bin/env bash
# Export-level measures on the author's HDR exports against qf-restack's (today), with the identity control.
set -u
S=/c/strehl-scratch/impl/qf-review-depthwin
E=/c/strehl-scratch/impl/qf-depthwin/exports
R=/c/strehl-scratch/impl/restack
T=$S/tables
cd $S/scripts
{
python -I pl.py expdiff $R/dragonfly/dragonfly-result-HDR-c20.avif $R/dragonfly/dragonfly-result-HDR-c20.avif; echo "exit $?"
python -I pl.py expdiff $R/green-gold-scarab/ladder/green-gold-scarab-ladder-result-HDR-c20.avif $E/L-off-HDR.avif; echo "exit $?"
python -I pl.py expdiff $R/dragonfly/dragonfly-result-HDR-c20.avif $E/D-win-HDR.avif; echo "exit $?"
python -I pl.py expdiff $R/green-gold-scarab/ladder/green-gold-scarab-ladder-result-HDR-c20.avif $E/L-win-HDR.avif; echo "exit $?"
python -I pl.py expdiff $R/glitter-weevil/glitter-weevil-result-HDR-3-c20.avif $E/W-win-HDR.avif; echo "exit $?"
} > $T/pl-expdiff.txt 2>&1
echo done
