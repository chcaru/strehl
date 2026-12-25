;; A stranger's module that asks to write a file: refused before anything is folded, as nothing is given.
(module
  (import "wasi_snapshot_preview1" "fd_write" (func (param i32 i32 i32 i32) (result i32)))
  (memory (export "memory") 4)
  (func (export "room") (param i32) (result i32) (i32.const 0))
  (func (export "vote") (param i32 i32 i32 i32 i32)))
