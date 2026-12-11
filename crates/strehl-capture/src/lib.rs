//! Capture orchestration. One camera owner; explicit card or RAM-to-PC storage.
pub mod backend;
pub mod bounds;
pub mod capacity;
#[cfg(debug_assertions)]
#[path = "demo-rig.rs"]
pub mod demo_rig;
pub mod focus_offset;
pub mod hold;
pub mod journal;
pub mod lan;
pub mod model;
pub mod power;
pub mod program;
pub mod ptp;
pub mod receiver;
#[path = "receiver-service.rs"]
pub mod receiver_service;
pub mod remote;
pub mod schedule;
pub mod session;
pub mod timing;
pub mod transfer;
pub mod transport;
pub mod worker;
