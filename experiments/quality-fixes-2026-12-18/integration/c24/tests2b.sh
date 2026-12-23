#!/bin/bash
# The tests written or touched for Stage 2b, in the lock (through lane24.py "run"). $1: log name.
exec bash C:/strehl-scratch/impl/qf-c24/check.sh "$1" test --locked --jobs 8 -p strehl-cli --lib -- --nocapture \
  the_speck_test_reads_frames_whose a_kept_key_names a_trial_setting_keeps the_record_names_the_repairs \
  the_member_plan_key fields_of_untested_samples n11_ nothing_is_added_to_a_key the_switch_parses the_switch_is_off_unless \
  bins_name base_samples_are_named \
  a_short_stack_takes_the_stored the_record_carries journal_records_round
