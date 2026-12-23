//! kernel-probe <cpu|gpu|read|fold> ...  Design probe for the agent toolbox, scratch only.
mod cpu;
mod data;
mod fold;
mod gpu;
mod guard;
mod kernels;
mod lang;
mod read;
fn main() {
    let a: Vec<String> = std::env::args().skip(1).collect();
    match a[0].as_str() {
        "cpu" => cpu::main(&a[1..]),
        "gpu" => gpu::main(&a[1..]),
        "guard" => guard::main(&a[1..]),
        "read" => read::main(&a[1..]),
        "fold" => fold::main(&a[1..]),
        other => panic!("{other}?"),
    }
}
