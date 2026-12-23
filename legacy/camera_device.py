"""Read DirectShow camera ranges and restore session changes on exit (Windows)."""
import ctypes as c
from dataclasses import dataclass
from uuid import UUID

P, L, R = c.c_void_p, c.c_long, c.POINTER(c.c_long)
OLE = c.OleDLL("ole32")
AUTO, MANUAL = 1, 2
EXPOSURE, FOCUS = 4, 6


def guid(value):
    return c.create_string_buffer(UUID(value).bytes_le)


def method(obj, slot, *args):
    address = c.cast(obj, c.POINTER(c.POINTER(P)))[0][slot]
    return c.WINFUNCTYPE(c.HRESULT, P, *args)(address)


def release(obj):
    if obj:
        address = c.cast(obj, c.POINTER(c.POINTER(P)))[0][2]
        c.WINFUNCTYPE(c.c_ulong, P)(address)(obj)


@dataclass(frozen=True)
class Range:
    low: int
    high: int
    step: int
    default: int
    modes: int
    value: int
    mode: int

    def snap(self, value):
        return min(self.high, max(self.low, self.low + round((value-self.low)/self.step)*self.step))


class Device:
    def __init__(self, index=0, *, video=False):
        self.ctrl = P()
        self.initialized = False
        self.ranges = {}
        self.changed = set()
        system, enum, moniker = P(), P(), P()
        try:
            OLE.CoInitializeEx(None, 2)
            self.initialized = True
            OLE.CoCreateInstance(guid("62BE5D10-60EB-11D0-BD3B-00A0C911CE86"), None, 1,
                                 guid("29840822-5B84-11D0-BD3B-00A0C911CE86"), c.byref(system))
            # ICreateDevEnum::CreateClassEnumerator, CLSID_VideoInputDeviceCategory
            method(system, 3, P, P, L)(system, guid("860BB310-5D01-11D0-BD3B-00A0C911CE86"),
                                        c.byref(enum), 0)
            if not enum:
                return
            for _ in range(index + 1):
                release(moniker)
                moniker = P()
                method(enum, 3, L, P, P)(enum, 1, c.byref(moniker), None)
                if not moniker:
                    return
            # IMoniker::BindToObject, IAMVideoProcAmp or IAMCameraControl
            iid = "C6E13360" if video else "C6E13370"
            method(moniker, 8, P, P, P, P)(moniker, None, None,
                guid(iid + "-30AC-11D0-A18C-00A0C9118956"), c.byref(self.ctrl))
            for prop in (range(10) if video else (EXPOSURE, FOCUS)):
                try:
                    data = [L() for _ in range(5)]
                    method(self.ctrl, 3, L, R, R, R, R, R)(self.ctrl, prop, *data)
                    spec = Range(*(i.value for i in data), *self.read(prop))
                    if spec.step > 0 and spec.high > spec.low and spec.modes & MANUAL:
                        self.ranges[prop] = spec
                except OSError:
                    continue
        except OSError as exc:
            self.error = str(exc)
        finally:
            for item in (moniker, enum, system):
                release(item)

    def read(self, prop):
        value, mode = L(), L()
        method(self.ctrl, 5, L, R, R)(self.ctrl, prop, value, mode)
        return value.value, mode.value

    def set(self, prop, value, mode):
        method(self.ctrl, 4, L, L, L)(self.ctrl, prop, value, mode)
        self.changed.add(prop)

    def close(self, *, restore=True):
        for prop in self.changed if restore else ():
            spec = self.ranges[prop]
            try:
                self.set(prop, spec.value, spec.mode)
            except OSError:
                pass
        release(self.ctrl)
        if self.initialized:
            OLE.CoUninitialize()
