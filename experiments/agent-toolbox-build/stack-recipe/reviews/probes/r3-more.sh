. /g/strehl-work/tb-review-stackrecipe/env.sh; cd $S
until grep -q '^exit' r3-takeout.log 2>/dev/null; do sleep 3; done
python -B r3-probes.py P.test_4_ended_by_force > r3-probes-4.log 2>&1
N='C:\strehl-scratch\impl\tb-review-stackrecipe-ntfs'; mkdir -p "$(cygpath -u $N)"
STREHL_TEST_TMP=$N TEMP=$N TMP=$N python -B r3-probes.py P.test_1_an_honest_keep_and_run P.test_2_work_named_by_hand P.test_3_a_junction_in_the_working_folder P.test_4_ended_by_force P.test_5_where_it_cannot P.test_6_new_roads_for_a_row > r3-probes-ntfs.log 2>&1
TREE_OF="$(cygpath -w $S/mendcopy/scripts)" python -B r3-probes.py P.test_1_an_honest_keep_and_run P.test_2_work_named_by_hand P.test_7_a_copy_that_passes P.test_8_the_book > r3-probes-mend.log 2>&1
python -B mendcopy/scripts/test-bench-withstack.py > r3-mend-set.log 2>&1
python -B r3-turn.py > r3-turn.log 2>&1; echo done >> r3-turn.log
