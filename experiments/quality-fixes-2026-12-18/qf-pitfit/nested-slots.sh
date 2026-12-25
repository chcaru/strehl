# bash nested-slots.sh <program>: each shape three times, 300 rounds a time, stopped after 30 s; how many did not end. held 0 = the same loops without a slot.
for shape in "4 24 24" "8 24 24" "16 24 24" "32 24 24" "8 4 4" "16 8 8" "32 16 16"; do
  for held in 1 0; do
    hung=0
    for i in 1 2 3; do timeout 30 "$1" $shape $held 300 > /dev/null || hung=$((hung + 1)); done
    echo "pool threads, groups at once, groups: $shape | slot held $held | $hung of 3 runs did not end"
  done
done
