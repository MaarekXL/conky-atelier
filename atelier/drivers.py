"""Plain names for the Linux drivers of the sensors, and why a computer may lack one."""

import re

from language import tr

# Driver of a graphics card, as in /sys/class/drm/card*/device/driver.
MAKERS = {"i915": "Intel", "xe": "Intel", "amdgpu": "AMD", "radeon": "AMD", "nouveau": "NVIDIA", "nvidia": "NVIDIA"}
# Driver of a sensor, as in /sys/class/hwmon/hwmon*/name. A name can continue after an underscore.
OWNERS = {
    "coretemp": "Intel processor", "k10temp": "AMD processor", "k8temp": "AMD processor", "zenpower": "AMD processor",
    "cpu": "Processor", "i915": "Intel graphics", "xe": "Intel graphics", "amdgpu": "AMD graphics", "radeon": "AMD graphics",
    "nouveau": "NVIDIA graphics", "nvme": "SSD", "drivetemp": "Disk", "iwlwifi": "Wi-Fi", "mt7921": "Wi-Fi", "ath11k": "Wi-Fi",
    "ath12k": "Wi-Fi", "rtw89": "Wi-Fi", "acpitz": "Motherboard", "spd5118": "Memory module", "jc42": "Memory module",
}
# Label given by the driver.
PLACES = {
    "tctl": "cooling control", "tdie": "chip", "edge": "chip", "junction": "hottest point", "mem": "memory", "vram": "memory",
    "pkg": "chip", "composite": "whole disk",
}


CARD = "This card or its driver does not give it. Graphics inside a processor have no sensor of their own."
# Why a measurement can be missing, when the reason is known.
REASONS = {
    **dict.fromkeys(("gpu.load", "gpu.temp", "gpu.memory", "gpu.freq", "gpu.power", "gpu.fan"), CARD),
    "gpu.active": "Only the Intel drivers give it. Follow the graphics load instead.",
    "cpu.power": "Linux keeps this counter for the administrator on most computers.",
    "battery.time": "It is only known while the battery discharges.",
    "sensor.fan": "Linux reports no fan. A desktop computer sometimes needs lm-sensors and its sensors-detect command.",
    "net.public": "It is asked on the internet, with your consent, once you choose this line.",
    "system.updates": "It needs apt, the package manager of Debian and Ubuntu.",
    **dict.fromkeys(("weather.temp", "weather.feels", "weather.humidity", "weather.rain", "weather.wind", "weather.high",
                     "weather.low", "weather.sky", "weather.icon", "weather.city"), "Choose a city in the settings first."),
    **dict.fromkeys(("media.title", "media.artist", "media.playing", "media.progress"), "No music player is open."),
}


def reason(source):
    return tr(REASONS.get(source.partition(":")[0], "This computer does not give this measurement."))


def card(item):
    """i915 #2 → Intel · i915 #2"""
    maker = MAKERS.get(item.partition(" #")[0])
    return f"{maker} · {item}" if maker else item


def sensor(item):
    """k10temp/Tdie → AMD processor · chip. An unknown sensor keeps its own name."""
    driver, _, title = item.partition("/")
    base, mark, copy = title.partition(" #")
    name, extra, number = driver.partition(" #")
    owner = OWNERS.get(name) or OWNERS.get(name.partition("_")[0])
    if base.startswith("Package id "):
        place = tr("whole processor") + ("" if base.endswith(" 0") else " " + base.rpartition(" ")[2])
    elif numbered := re.fullmatch(r"(temp|sensor |fan|core )(\d+)", base.lower()):
        kinds = {"fan": tr("fan {n}"), "core ": tr("core {n}")}
        place = kinds.get(numbered[1], tr("sensor {n}")).format(n=numbered[2])
    elif base.lower() in PLACES:
        place = tr(PLACES[base.lower()])
    else:
        place = base
    return (tr(owner) if owner else name) + extra + number + " · " + place + mark + copy
