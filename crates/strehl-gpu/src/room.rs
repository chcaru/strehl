//! X1 step 4 (frontier plan 2026-12-10, section 8.5): room on the device
//! before a fold starts. Vulkan's `VK_EXT_memory_budget` reports, per memory
//! heap, the budget the system gives this process now (smaller when other
//! processes hold the card) and this process's own use. The fold compares
//! what is left with its own estimate ([`crate::GpuFold::estimate_bytes`]).
//! Without the extension nothing is reported and nothing is checked.
//!
//! MEASURED on 2026-12-10 (RTX 5090, Windows): with another process holding
//! 28 GiB of the 32 GiB card, this process's Vulkan budget still read
//! 30979 MB (31419 MB with the card free): the budget does not see other
//! processes' memory. Where NVIDIA's management library is installed with
//! the driver (`nvml.dll`, `libnvidia-ml.so.1`), the card's own free memory
//! is read too ([`Room::card_free`]) and the smaller of the two is what is
//! free. Neither is required.
use ash::vk;

/// The device-local heap's budget for this process and its use, in bytes.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Room {
    pub budget: u64,
    pub used: u64,
    /// The heap's size.
    pub heap: u64,
    /// The card's free memory over every process, from the vendor's
    /// management library when it is installed.
    pub card_free: Option<u64>,
}

impl Room {
    /// What this process may still allocate: its budget less its use, and
    /// no more than the card has free.
    pub fn free(&self) -> u64 {
        let own = self.budget.saturating_sub(self.used);
        self.card_free.map_or(own, |card| own.min(card))
    }
}

/// The current device's room, or `None` when there is no device or the
/// backend does not report a budget. Builds the device if needed.
pub fn memory_room() -> Option<Room> {
    let ctx = crate::context::shared().ok()?;
    let mut room = room_of(&ctx.device)?;
    room.card_free = nvml::free_bytes(&ctx.adapter);
    Some(room)
}

/// The largest device-local heap's budget and use (a second, small
/// device-local heap is the host-visible window onto the same memory).
pub(crate) fn room_of(device: &wgpu::Device) -> Option<Room> {
    // SAFETY: the hal device is only read (its physical device and
    // instance), not used to create or destroy anything.
    let hal = unsafe { device.as_hal::<wgpu::hal::api::Vulkan>() }?;
    if !hal
        .enabled_device_extensions()
        .contains(&ash::ext::memory_budget::NAME)
    {
        return None;
    }
    let instance = hal.shared_instance().raw_instance();
    let mut budget = vk::PhysicalDeviceMemoryBudgetPropertiesEXT::default();
    let heaps = {
        let mut props = vk::PhysicalDeviceMemoryProperties2::default().push_next(&mut budget);
        // SAFETY: a query into structures owned here; the extension is
        // enabled on this device (checked above) and the instance is at
        // least Vulkan 1.1 (wgpu requires it).
        unsafe {
            instance.get_physical_device_memory_properties2(hal.raw_physical_device(), &mut props)
        };
        props.memory_properties
    };
    let count = (heaps.memory_heap_count as usize).min(vk::MAX_MEMORY_HEAPS);
    (0..count)
        .filter(|&i| {
            heaps.memory_heaps[i]
                .flags
                .contains(vk::MemoryHeapFlags::DEVICE_LOCAL)
        })
        .max_by_key(|&i| heaps.memory_heaps[i].size)
        .map(|i| Room {
            budget: budget.heap_budget[i],
            used: budget.heap_usage[i],
            heap: heaps.memory_heaps[i].size,
            card_free: None,
        })
}

/// NVIDIA's management library, loaded at run time when present (it ships
/// with the driver); nothing is linked.
mod nvml {
    use std::ffi::{c_char, c_int, c_uint, c_void};
    use std::sync::OnceLock;

    #[repr(C)]
    struct Memory {
        total: u64,
        free: u64,
        used: u64,
    }

    type Init = unsafe extern "C" fn() -> c_int;
    type Count = unsafe extern "C" fn(*mut c_uint) -> c_int;
    type Handle = unsafe extern "C" fn(c_uint, *mut *mut c_void) -> c_int;
    type Name = unsafe extern "C" fn(*mut c_void, *mut c_char, c_uint) -> c_int;
    type MemInfo = unsafe extern "C" fn(*mut c_void, *mut Memory) -> c_int;

    struct Lib {
        _lib: libloading::Library,
        count: Count,
        handle: Handle,
        name: Name,
        mem: MemInfo,
    }

    fn lib() -> Option<&'static Lib> {
        static LIB: OnceLock<Option<Lib>> = OnceLock::new();
        LIB.get_or_init(|| {
            let file = if cfg!(windows) {
                "nvml.dll"
            } else {
                "libnvidia-ml.so.1"
            };
            // SAFETY: the driver's own library, loaded by name; its
            // initialiser has no preconditions.
            unsafe {
                let lib = libloading::Library::new(file).ok()?;
                let init: Init = *lib.get(b"nvmlInit_v2\0").ok()?;
                let count: Count = *lib.get(b"nvmlDeviceGetCount_v2\0").ok()?;
                let handle: Handle = *lib.get(b"nvmlDeviceGetHandleByIndex_v2\0").ok()?;
                let name: Name = *lib.get(b"nvmlDeviceGetName\0").ok()?;
                let mem: MemInfo = *lib.get(b"nvmlDeviceGetMemoryInfo\0").ok()?;
                (init() == 0).then_some(Lib {
                    _lib: lib,
                    count,
                    handle,
                    name,
                    mem,
                })
            }
        })
        .as_ref()
    }

    /// The free memory of the card named `adapter` (the first of that
    /// name), or `None`.
    pub(super) fn free_bytes(adapter: &str) -> Option<u64> {
        let l = lib()?;
        // SAFETY: every call gets valid out-pointers to storage owned
        // here, with the sizes NVML documents (a name of at most 96 bytes).
        unsafe {
            let mut n: c_uint = 0;
            if (l.count)(&mut n) != 0 {
                return None;
            }
            for i in 0..n {
                let mut device: *mut c_void = std::ptr::null_mut();
                if (l.handle)(i, &mut device) != 0 {
                    continue;
                }
                let mut buf = [0 as c_char; 96];
                if (l.name)(device, buf.as_mut_ptr(), buf.len() as c_uint) != 0 {
                    continue;
                }
                let name = std::ffi::CStr::from_ptr(buf.as_ptr()).to_string_lossy();
                if name.trim() != adapter.trim() {
                    continue;
                }
                let mut m = Memory {
                    total: 0,
                    free: 0,
                    used: 0,
                };
                if (l.mem)(device, &mut m) == 0 {
                    return Some(m.free);
                }
            }
        }
        None
    }
}

#[cfg(test)]
mod tests {
    use super::Room;

    #[test]
    fn free_is_the_budget_less_this_process_use() {
        let r = Room {
            budget: 10 << 30,
            used: 3 << 30,
            heap: 32 << 30,
            card_free: None,
        };
        assert_eq!(r.free(), 7 << 30);
        // Another process holding the card: the card's own free memory wins.
        let filled = Room {
            card_free: Some(2 << 30),
            ..r
        };
        assert_eq!(filled.free(), 2 << 30);
        let roomy = Room {
            card_free: Some(20 << 30),
            ..r
        };
        assert_eq!(roomy.free(), 7 << 30);
        let over = Room {
            used: 11 << 30,
            ..r
        };
        assert_eq!(over.free(), 0);
    }
}
