// As the workspace calls them with every switch off.
macro_rules! fill { ($s:expr, $h:expr, $m:expr, $b:expr) => { plan_fill($s, $h, $m, $b, &super::super::plan_settings::PlanSettings::default(), None) } }
macro_rules! test_pair { ($o:expr, $c:expr) => { test_shutters_within($o, $c, LONG_MAX_S) } }
macro_rules! survey_pair { ($o:expr, $c:expr, $t:expr) => { survey_shutters_within($o, $c, $t, LONG_MAX_S) } }
macro_rules! arms_at { ($r:expr, $cmp:expr, $at:expr, $l:expr, $o:expr, $reach:expr, $off:expr) => { arms($r, $cmp, $at, $l, $o, $reach, $off, ARM_LONG_MAX_S) } }
