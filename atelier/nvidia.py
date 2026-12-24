"""Readings of the first NVIDIA card, from the library installed with the NVIDIA driver."""

import ctypes
from pathlib import Path

DRIVER = Path("/proc/driver/nvidia/version")
DEVICES = Path("/sys/bus/pci/drivers/nvidia")
_library = _handle = None


class Usage(ctypes.Structure):
    _fields_ = [("gpu", ctypes.c_uint), ("memory", ctypes.c_uint)]


class Memory(ctypes.Structure):
    _fields_ = [("total", ctypes.c_ulonglong), ("free", ctypes.c_ulonglong), ("used", ctypes.c_ulonglong)]


def present():
    return DRIVER.exists()


def asleep():
    """A laptop powers its NVIDIA card down. Reading a sensor would wake it and drain the battery."""
    states = [path.read_text().strip() for path in DEVICES.glob("0000:*/power/runtime_status")]
    return bool(states) and all(state == "suspended" for state in states)


def ask(function, *args):
    if getattr(_library, function)(*args) != 0:
        raise ValueError(function)


def connect():
    global _library, _handle
    if _handle is None:
        _library = ctypes.CDLL("libnvidia-ml.so.1")
        ask("nvmlInit_v2")
        handle = ctypes.c_void_p()
        ask("nvmlDeviceGetHandleByIndex_v2", ctypes.c_uint(0), ctypes.byref(handle))
        _handle = handle
    return _handle


def read(key):
    """load, temp, memory, freq or power. None when the card is asleep or has no such sensor."""
    if key not in ("load", "temp", "memory", "freq", "power") or asleep():
        return None
    card = connect()
    if key == "load":
        usage = Usage()
        ask("nvmlDeviceGetUtilizationRates", card, ctypes.byref(usage))
        return float(usage.gpu)
    if key == "memory":
        memory = Memory()
        ask("nvmlDeviceGetMemoryInfo", card, ctypes.byref(memory))
        return 100 * memory.used / memory.total
    value = ctypes.c_uint()
    if key == "power":
        ask("nvmlDeviceGetPowerUsage", card, ctypes.byref(value))
        return value.value / 1000
    # Sensor 0 is the graphics chip, clock 0 the graphics clock.
    ask("nvmlDeviceGetTemperature" if key == "temp" else "nvmlDeviceGetClockInfo", card, ctypes.c_uint(0),
        ctypes.byref(value))
    return float(value.value)
