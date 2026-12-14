#!/bin/sh
# Lane screen-rest: the A/B renders for P4's exact assembly, one after another, each waiting for the GPU lock.
cd /c/strehl-scratch/impl/screen-rest || exit 1
EXE=C:/strehl-scratch/impl/screen-rest/bin/strehl-cli.exe
PROD=C:/strehl-scratch/frontier/caps/stack-1796903300319-8919
A1=C:/strehl-scratch/impl/rig/caps/night5/stack-1797245186087-52011
STORE=C:/strehl-scratch/impl/screen-rest/store/owner-optical-cutoffs.json
python -X faulthandler scripts/render.py prod-default $EXE $PROD STORE_IN=$STORE; echo "prod-default rc $?"
python -X faulthandler scripts/render.py prod-exact $EXE $PROD STORE_IN=$STORE STREHL_PIXEL_SHIFT_ASSEMBLY=exact; echo "prod-exact rc $?"
python -X faulthandler scripts/render.py a1-default $EXE $A1 STORE_IN=$STORE; echo "a1-default rc $?"
python -X faulthandler scripts/render.py a1-exact $EXE $A1 STORE_IN=$STORE STREHL_PIXEL_SHIFT_ASSEMBLY=exact; echo "a1-exact rc $?"
