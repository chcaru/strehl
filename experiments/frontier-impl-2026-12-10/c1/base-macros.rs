macro_rules! fill { ($s:expr, $h:expr, $m:expr, $b:expr) => { fill_with($s, $h, $m, $b) } }
macro_rules! test_pair { ($o:expr, $c:expr) => { test_shutters($o, $c) } }
macro_rules! survey_pair { ($o:expr, $c:expr, $t:expr) => { survey_shutters($o, $c, $t) } }
macro_rules! arms_at { ($r:expr, $cmp:expr, $at:expr, $l:expr, $o:expr, $reach:expr, $off:expr) => { arms($r, $cmp, $at, $l, $o, $reach, $off) } }
