;; A module that never comes back from `room`, which is called before the engine's clock runs.
(module
  (memory (export "memory") 4)
  (func (export "room") (param i32) (result i32) (loop $l (br $l)) (i32.const 0))
  (func (export "vote") (param i32 i32 i32 i32 i32)))
