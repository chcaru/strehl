;; A module that writes past its own memory: stopped, and the fold fails.
(module
  (memory (export "memory") 4)
  (func (export "room") (param i32) (result i32) (i32.const 0))
  (func (export "vote") (param i32 i32 i32 i32 i32) (i32.store (i32.const -4) (i32.const 7))))
