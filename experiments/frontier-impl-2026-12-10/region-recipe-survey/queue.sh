#!/bin/sh
# Region-recipe survey: the owner's weevil (D:\StrehlCaptures\stack-1795460665629-8651, 199 four-shot planes), read in
# place (the capture listing is compared before and after every render; nothing is written there), on the installed
# build's command line (candidate 10), each render against a fresh copy of the owner's store:
#   asis   : as the affected run of 2026-12-05 was given it, with --region-recipe (the run's own recipe, copied);
#   first  : as a first stack after a capture is, without it;
#   first2 : the same again (the null).
E=C:/strehl-scratch/impl/wt/restore-short/experiments/frontier-impl-2026-12-10
R="python -I $E/region-recipe-survey/render.py"
X=C:/strehl-scratch/impl/integration/c10/package/strehl-cli.exe
S=C:/strehl-scratch/impl/restore-short/owner-store
I=C:/strehl-scratch/impl/restore-short/inputs
OWN="STORE_IN=$S/optical-cutoffs.json CHOICES_IN=$S/optical-restore-choices.json"
W=D:/StrehlCaptures/stack-1795460665629-8651
$R asis $X $W $OWN ARG=--region-recipe ARG=$I/region-recipe.json KEEP_MASTER=1 KEEP_RESULT=1
$R first $X $W $OWN KEEP_MASTER=1 KEEP_RESULT=1
$R first2 $X $W $OWN
