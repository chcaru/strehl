;; A module whose vote never ends: stopped after its second, and the fold fails.
(module
  (memory (export "memory") 4)
  (func (export "room") (param i32) (result i32) (i32.const 0))
  (func (export "vote") (param i32 i32 i32 i32 i32) (loop $l (br $l))))
