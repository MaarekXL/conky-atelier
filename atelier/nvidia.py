"""Readings of the NVIDIA cards, from the library installed with the NVIDIA driver."""

import ctypes
from pathlib import Path

DRIVER = Path("/proc/driver/nvidia/version")
DEVICES = Path("/sys/bus/pci/drivers/nvidia")
CARDS = Path("/proc/driver/nvidia/gpus")  # one folder for each card, in the order of the library
_library = None
_handles = {}


class Usage(ctypes.Structure):
    _fields_ = [("gpu", ctypes.c_uint), ("memory", ctypes.c_uint)]


class Memory(ctypes.Structure):
    _fields_ = [("total", ctypes.c_ulonglong), ("free", ctypes.c_ulonglong), ("used", ctypes.c_ulonglong)]


class Fan(ctypes.Structure):
    _fields_ = [("version", ctypes.c_uint), ("fan", ctypes.c_uint), ("speed", ctypes.c_uint)]


class Heat(ctypes.Structure):
    _fields_ = [("version", ctypes.c_uint), ("sensor", ctypes.c_uint), ("degrees", ctypes.c_int)]


def first_version(kind):
    """An empty structure that announces its size, as the newer functions expect."""
    return kind(version=ctypes.sizeof(kind) | 1 << 24)


def present():
    return DRIVER.exists()


def count():
    """Without calling the library, which would wake a sleeping card."""
    return max(1, len(list(CARDS.glob("*"))))


def asleep(index=0):
    """A laptop powers its NVIDIA card down. Reading a sensor would wake it and drain the battery."""
    states = [path.read_text().strip() for path in sorted(DEVICES.glob("*:*/power/runtime_status"))]
    return index < len(states) and states[index] == "suspended"


def ask(function, *args):
    try:
        answer = getattr(_library, function)(*args)
    except AttributeError as error:  # an older driver
        raise ValueError(function) from error
    if answer != 0:
        raise ValueError(function)


def connect(index):
    global _library
    if _library is None:
        _library = ctypes.CDLL("libnvidia-ml.so.1")
        ask("nvmlInit_v2")
    if index not in _handles:
        handle = ctypes.c_void_p()
        ask("nvmlDeviceGetHandleByIndex_v2", ctypes.c_uint(index), ctypes.byref(handle))
        _handles[index] = handle
    return _handles[index]


def temperature(card):
    """Sensor 0 is the chip. The first function is about to disappear, the second one is too recent for older drivers."""
    value, heat = ctypes.c_uint(), first_version(Heat)
    try:
        ask("nvmlDeviceGetTemperature", card, ctypes.c_uint(0), ctypes.byref(value))
        return float(value.value)
    except ValueError:
        ask("nvmlDeviceGetTemperatureV", card, ctypes.byref(heat))
        return float(heat.degrees)


def read(key, index=0):
    """load, temp, memory, freq, power or fan. None when the card is asleep or has no such sensor."""
    if key not in ("load", "temp", "memory", "freq", "power", "fan") or asleep(index):
        return None
    card = connect(index)
    if key == "temp":
        return temperature(card)
    if key == "fan":
        fan = first_version(Fan)
        ask("nvmlDeviceGetFanSpeedRPM", card, ctypes.byref(fan))
        return float(fan.speed)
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
    ask("nvmlDeviceGetClockInfo", card, ctypes.c_uint(0), ctypes.byref(value))  # clock 0 is the graphics one
    return float(value.value)
