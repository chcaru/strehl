#!/usr/bin/env bash
# Candidate 23: the two m194 tests that fail on one side only, run alone (3 times each, under the lock) on the
# head's and the base's CLI test binaries.
S=/c/strehl-scratch/impl/integration/c23/scripts; C=/c/strehl-scratch/impl/integration/c23; O=$C/checks
GB='C:/PROGRA~1/Git/bin/bash.exe'
cat > $C/m194-run.sh <<'IN'
C=/c/strehl-scratch/impl/integration/c23
for arm in head base; do
  for t in merge_cmd::gatefloor::m194c_independent_tests::independent_actual_writer_layout_and_power merge_cmd::known_scene_benchmark::band_admission_benchmark::m194d_independent_consumer_tests::independent_candidate_layout_and_source_power; do
    for i in 1 2 3; do
      $C/cli-tests-$arm.exe --exact $t --test-threads 1 > $C/checks/m194-$arm-$(echo $t | awk -F:: '{print $NF}')-$i.log 2>&1
      echo "$arm $(echo $t | awk -F:: '{print $NF}') run $i exit $?"
    done
  done
done
IN
python -I $S/lock23.py m194 --min-gb 20 -- "$GB" C:/strehl-scratch/impl/integration/c23/m194-run.sh
