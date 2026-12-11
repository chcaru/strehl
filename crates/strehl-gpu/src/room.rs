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
    /// How the management library's card was matched to this adapter.
    pub card: CardMatch,
}

/// How [`Room::card_free`]'s card was found among the management library's.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum CardMatch {
    /// No reading.
    None,
    /// By its PCI address: this adapter's own card.
    Bus,
    /// By its name only (the backend gave no PCI address); `same_name`
    /// cards carry that name, so above one the reading may be another's.
    Name { same_name: u32 },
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
    if let Some((free, how)) = nvml::free_bytes(&ctx.adapter, pci_address(&ctx.pci_bus)) {
        room.card_free = Some(free);
        room.card = how;
    }
    Some(room)
}

/// A PCI address: domain, bus, device.
type PciAddress = (u32, u32, u32);

/// `domain:bus:device.function` (hexadecimal, as wgpu writes it) as
/// (domain, bus, device), or `None`.
fn pci_address(text: &str) -> Option<PciAddress> {
    let (domain, rest) = text.trim().split_once(':')?;
    let (bus, rest) = rest.split_once(':')?;
    let device = rest.split('.').next()?;
    Some((
        u32::from_str_radix(domain, 16).ok()?,
        u32::from_str_radix(bus, 16).ok()?,
        u32::from_str_radix(device, 16).ok()?,
    ))
}

/// Which of the management library's `cards` (name, PCI address) is the
/// adapter `name` at `bus`: by address when both have one, else by name
/// (the first of that name, with how many share it).
fn pick(
    name: &str,
    bus: Option<PciAddress>,
    cards: &[(String, Option<PciAddress>)],
) -> Option<(usize, CardMatch)> {
    if let Some(bus) = bus {
        if let Some(i) = cards.iter().position(|c| c.1 == Some(bus)) {
            return Some((i, CardMatch::Bus));
        }
        // An address the library does not list: not this adapter's card,
        // unless the library gave no addresses at all.
        if cards.iter().any(|c| c.1.is_some()) {
            return None;
        }
    }
    let same: Vec<usize> = (0..cards.len())
        .filter(|&i| cards[i].0.trim() == name.trim())
        .collect();
    let first = *same.first()?;
    Some((
        first,
        CardMatch::Name {
            same_name: same.len() as u32,
        },
    ))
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
            card: CardMatch::None,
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
    type PciInfo = unsafe extern "C" fn(*mut c_void, *mut Pci) -> c_int;

    /// `nvmlPciInfo_t`.
    #[repr(C)]
    struct Pci {
        bus_id_legacy: [c_char; 16],
        domain: c_uint,
        bus: c_uint,
        device: c_uint,
        pci_device_id: c_uint,
        pci_sub_system_id: c_uint,
        bus_id: [c_char; 32],
    }

    struct Lib {
        _lib: libloading::Library,
        count: Count,
        handle: Handle,
        name: Name,
        mem: MemInfo,
        pci: Option<PciInfo>,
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
                let pci: Option<PciInfo> = lib.get(b"nvmlDeviceGetPciInfo_v3\0").ok().map(|f| *f);
                (init() == 0).then_some(Lib {
                    _lib: lib,
                    count,
                    handle,
                    name,
                    mem,
                    pci,
                })
            }
        })
        .as_ref()
    }

    /// The free memory of the adapter `name` at PCI address `bus` (see
    /// [`super::pick`]), and how its card was matched; `None` without the
    /// library or a match.
    pub(super) fn free_bytes(
        name: &str,
        bus: Option<super::PciAddress>,
    ) -> Option<(u64, super::CardMatch)> {
        let l = lib()?;
        let mut cards = Vec::new();
        let mut handles = Vec::new();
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
                let card_name = std::ffi::CStr::from_ptr(buf.as_ptr())
                    .to_string_lossy()
                    .into_owned();
                let address = l.pci.and_then(|pci| {
                    let mut p: Pci = std::mem::zeroed();
                    (pci(device, &mut p) == 0).then_some((p.domain, p.bus, p.device))
                });
                cards.push((card_name, address));
                handles.push(device);
            }
            let (i, how) = super::pick(name, bus, &cards)?;
            let mut m = Memory {
                total: 0,
                free: 0,
                used: 0,
            };
            ((l.mem)(handles[i], &mut m) == 0).then_some((m.free, how))
        }
    }
}

#[cfg(test)]
mod tests {
    use super::{CardMatch, Room, pci_address, pick};

    #[test]
    fn free_is_the_budget_less_this_process_use() {
        let r = Room {
            budget: 10 << 30,
            used: 3 << 30,
            heap: 32 << 30,
            card_free: None,
            card: CardMatch::None,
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

    #[test]
    fn the_card_is_matched_by_its_pci_address_before_its_name() {
        assert_eq!(pci_address("0000:01:00.0"), Some((0, 1, 0)));
        assert_eq!(pci_address("0001:2a:1f.3"), Some((1, 0x2a, 0x1f)));
        assert_eq!(pci_address(""), None);
        let twins = [
            ("NVIDIA GeForce RTX 5090".to_owned(), Some((0, 1, 0))),
            ("NVIDIA GeForce RTX 5090".to_owned(), Some((0, 0x41, 0))),
        ];
        // Two identical cards: the address picks the second.
        assert_eq!(
            pick("NVIDIA GeForce RTX 5090", Some((0, 0x41, 0)), &twins),
            Some((1, CardMatch::Bus))
        );
        // No address from the backend: the first of the name, said to be
        // one of two.
        assert_eq!(
            pick("NVIDIA GeForce RTX 5090", None, &twins),
            Some((0, CardMatch::Name { same_name: 2 }))
        );
        // An address the library does not list is not matched by name.
        assert_eq!(
            pick("NVIDIA GeForce RTX 5090", Some((0, 9, 0)), &twins),
            None
        );
        // A library without addresses falls back to the name.
        let unaddressed = [("NVIDIA GeForce RTX 5090".to_owned(), None)];
        assert_eq!(
            pick("NVIDIA GeForce RTX 5090", Some((0, 1, 0)), &unaddressed),
            Some((0, CardMatch::Name { same_name: 1 }))
        );
        assert_eq!(pick("AMD Radeon", None, &unaddressed), None);
    }
}
