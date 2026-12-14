$s = 'C:/strehl-scratch/impl/review-screen'
$exe = "$s/bin/strehl-cli.exe"
$store = "STORE_IN=$s/store/owner-optical-cutoffs.json"
$son = 'C:/strehl-scratch/impl/rig/caps/night5/stack-1797247975739-52011'
$d1 = 'C:/strehl-scratch/impl/rig/caps/night5/stack-1797247677323-52011'
python "$s/scripts/render.py" son-default $exe $son $store
python "$s/scripts/render.py" son-exact $exe $son $store STREHL_PIXEL_SHIFT_ASSEMBLY=exact
python "$s/scripts/render.py" d1-default $exe $d1 $store
python "$s/scripts/render.py" d1-exact $exe $d1 $store STREHL_PIXEL_SHIFT_ASSEMBLY=exact
