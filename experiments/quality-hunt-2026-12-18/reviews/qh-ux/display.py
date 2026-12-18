"""Read-only: each active display path's advanced-colour state, as Windows reports it now.

Calls only QueryDisplayConfig and DisplayConfigGetDeviceInfo with GET types (target name, advanced
colour info, advanced colour info 2, SDR white level). Changes nothing.
"""
import ctypes
from ctypes import wintypes as W

u32 = ctypes.windll.user32


class LUID(ctypes.Structure):
    _fields_ = [("LowPart", W.DWORD), ("HighPart", W.LONG)]


class HEADER(ctypes.Structure):
    _fields_ = [("type", ctypes.c_int32), ("size", ctypes.c_uint32), ("adapterId", LUID), ("id", ctypes.c_uint32)]


class PATH(ctypes.Structure):
    _fields_ = [("s_adapter", LUID), ("s_id", ctypes.c_uint32), ("s_mode", ctypes.c_uint32), ("s_flags", ctypes.c_uint32),
                ("t_adapter", LUID), ("t_id", ctypes.c_uint32), ("t_mode", ctypes.c_uint32), ("tech", ctypes.c_uint32),
                ("rot", ctypes.c_uint32), ("scal", ctypes.c_uint32), ("rn", ctypes.c_uint32), ("rd", ctypes.c_uint32),
                ("scan", ctypes.c_uint32), ("avail", ctypes.c_int32), ("t_flags", ctypes.c_uint32), ("flags", ctypes.c_uint32)]


class TARGETNAME(ctypes.Structure):
    _fields_ = [("header", HEADER), ("flags", ctypes.c_uint32), ("tech", ctypes.c_uint32), ("mfg", ctypes.c_uint16),
                ("product", ctypes.c_uint16), ("conn", ctypes.c_uint32), ("friendly", ctypes.c_wchar * 64),
                ("path", ctypes.c_wchar * 128)]


class ACI(ctypes.Structure):  # DISPLAYCONFIG_GET_ADVANCED_COLOR_INFO (type 9)
    _fields_ = [("header", HEADER), ("value", ctypes.c_uint32), ("encoding", ctypes.c_uint32), ("bits", ctypes.c_uint32)]


class ACI2(ctypes.Structure):  # DISPLAYCONFIG_GET_ADVANCED_COLOR_INFO_2 (type 15, Windows 11 24H2)
    _fields_ = [("header", HEADER), ("value", ctypes.c_uint32), ("encoding", ctypes.c_uint32), ("bits", ctypes.c_uint32),
                ("mode", ctypes.c_uint32)]


class WHITE(ctypes.Structure):
    _fields_ = [("header", HEADER), ("level", ctypes.c_uint32)]


QDC_ONLY_ACTIVE_PATHS = 2
n_paths, n_modes = ctypes.c_uint32(), ctypes.c_uint32()
assert u32.GetDisplayConfigBufferSizes(QDC_ONLY_ACTIVE_PATHS, ctypes.byref(n_paths), ctypes.byref(n_modes)) == 0
paths = (PATH * n_paths.value)()
modes = (ctypes.c_byte * (64 * n_modes.value))()
rc = u32.QueryDisplayConfig(QDC_ONLY_ACTIVE_PATHS, ctypes.byref(n_paths), paths, ctypes.byref(n_modes), modes, None)
print("QueryDisplayConfig", rc, "paths", n_paths.value)


def get(struct, kind, p):
    s = struct()
    s.header.type, s.header.size, s.header.adapterId, s.header.id = kind, ctypes.sizeof(struct), p.t_adapter, p.t_id
    return u32.DisplayConfigGetDeviceInfo(ctypes.byref(s.header)), s


for p in paths[: n_paths.value]:
    rc, name = get(TARGETNAME, 2, p)
    print("display:", name.friendly if rc == 0 else f"(name rc {rc})", "tech", p.tech, "refresh",
          p.rn / max(p.rd, 1))
    rc, a = get(ACI, 9, p)
    if rc == 0:
        v = a.value
        print("  info 1: supported", v & 1, "enabled", (v >> 1) & 1, "wideColorEnforced", (v >> 2) & 1,
              "forceDisabled", (v >> 3) & 1, "encoding", a.encoding, "bits", a.bits)
    else:
        print("  info 1 rc", rc)
    rc, b = get(ACI2, 15, p)
    if rc == 0:
        v = b.value
        mode = {0: "SDR", 1: "WCG (SDR with automatic colour management)", 2: "HDR"}.get(b.mode, b.mode)
        print("  info 2: advancedColorSupported", v & 1, "advancedColorActive", (v >> 1) & 1,
              "limitedByPolicy", (v >> 3) & 1, "hdrSupported", (v >> 4) & 1, "hdrUserEnabled", (v >> 5) & 1,
              "wideColorSupported", (v >> 6) & 1, "wideColorUserEnabled", (v >> 7) & 1,
              "encoding", b.encoding, "bits", b.bits, "activeColorMode", mode)
    else:
        print("  info 2 rc", rc, "(type 15 needs Windows 11 24H2)")
    rc, w = get(WHITE, 11, p)
    print("  SDR white level", (w.level / 1000 * 80) if rc == 0 else f"rc {rc}", "nits")
