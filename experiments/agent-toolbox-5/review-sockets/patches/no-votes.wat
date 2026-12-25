;; Every vote taken away: a module nobody can overlook, if it is asked.
(module
  (memory (export "memory") 4)
  (func (export "room") (param i32) (result i32) (i32.const 0))
  (func (export "vote") (param $head i32) (param $n i32) (param $ev i32) (param $vv i32) (param $out i32)
    (memory.fill (local.get $out) (i32.const 0) (i32.mul (local.get $n) (i32.const 4)))))
