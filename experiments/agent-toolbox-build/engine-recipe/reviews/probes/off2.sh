. /g/strehl-work/tb-review-engine-recipe/env.sh; unset STREHL_CAPTURES STREHL_FOURSHOT_CAPTURES; cd $S
python -B win.py "$MAINX" main2 off2 > win-main2.log 2>&1; echo main rc $?
python -B win.py 'G:\strehl-work\tb-review-engine-recipe\bin\strehl-0a1d03718.exe' mine2 off2 > win-mine2.log 2>&1; echo mine rc $?
