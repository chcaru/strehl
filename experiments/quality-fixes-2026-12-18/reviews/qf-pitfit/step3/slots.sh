# bash slots.sh <program> <runs> <seconds>: threads, groups at once, groups; how many runs of 300 rounds did not end
for shape in "16 24 24" "32 24 24" "8 24 24"; do for cure in 0 1 2 3; do hung=0
  for i in $(seq $2); do timeout $3 $1 $shape $cure 300 > /dev/null || hung=$((hung+1)); done
  echo "$shape | cure $cure | $hung of $2 did not end"; done; done
