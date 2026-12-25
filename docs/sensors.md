# Where the readings come from

Atelier reads the files and libraries that Linux and the drivers provide. It installs no driver and asks for no password. This page lists the source of each reading, by maker, to check a value or understand why it is missing.

In the list of measurements, each line names the maker, then the driver when there are several cards: “Intel · i915”, “AMD · amdgpu”, “NVIDIA · nvidia”.

## Graphics card

| Reading | AMD (`amdgpu`) | Intel (`i915`, `xe`) | NVIDIA (`nvidia`) |
|---|---|---|---|
| Graphics load | `gpu_busy_percent` | Work of the programs, in `/proc/*/fdinfo` | `nvmlDeviceGetUtilizationRates` |
| Graphics awake time | — | `rc6_residency_ms` or `idle_residency_ms` | — |
| Graphics temperature | `temp1_input` | `temp1_input` with i915, `temp2_input` with xe, on a separate card | `nvmlDeviceGetTemperature` |
| Graphics memory used | `mem_info_vram_used` | — | `nvmlDeviceGetMemoryInfo` |
| Graphics frequency | `freq1_input` | `rps_act_freq_mhz` or `act_freq` | `nvmlDeviceGetClockInfo` |
| Graphics power | `power1_average` or `power1_input` | Computed from `energy1_input`, on a separate card | `nvmlDeviceGetPowerUsage` |
| Graphics fan (1.12.1) | `fan1_input` | `fan1_input`, on a separate card | `nvmlDeviceGetFanSpeedRPM` |

- **Intel load** (1.12.1). Intel gives no figure for the whole card. Its drivers count the work of each program, and Linux only shows you your own. Atelier adds them up and keeps the busiest engine. A program of another user is therefore not counted. The awake time covers the whole card, but a card that is awake is not always busy.
- **Graphics inside the processor.** It has neither a fan nor a temperature of its own: follow the processor temperature. With AMD, its power includes the processor.
- **Sleeping card.** On a laptop with two cards, reading a sensor could wake the second one and drain the battery. While it sleeps, its readings are unavailable.
- **NVIDIA.** The readings need the NVIDIA driver and its `libnvidia-ml.so.1` library. Each card has its own line since 1.12.1. The free `nouveau` driver gives the temperature and the fan of some cards, but neither the load nor the memory.

## Processor

| Reading | Source |
|---|---|
| Load, frequency, load average | `/proc/stat`, `cpufreq`, `/proc/loadavg` |
| Temperature, Intel | `coretemp`, the “Package id” sensor |
| Temperature, AMD | `k10temp`, `Tdie` first, otherwise `Tctl` |
| Processor power (1.12.1) | Computed from `energy_uj` in `/sys/class/powercap` |

Some AMD processors shift `Tctl` upwards to drive the fans. That is why Atelier prefers `Tdie`, the temperature of the chip, when it exists.

**Processor power** is unavailable on most computers: Linux keeps this counter for the administrator, because it could help a program guess secrets. Atelier does not change this protection.

## Other sensors

**Temperature sensor**, **Fan speed** and **Voltage** list everything in `/sys/class/hwmon`. Atelier translates the common drivers: `nvme` becomes “SSD”, `iwlwifi` “Wi-Fi”, `acpitz` “Motherboard”. An unknown driver keeps its name. A desktop computer sometimes needs `lm-sensors` and its `sensors-detect` command to show the fans of its motherboard.

## Addresses

| Reading | Source | Goes on the internet |
|---|---|---|
| Private IP address | The network interface in use | No |
| Public IP address (1.12.1) | `api.ipify.org` | Yes, after your consent |

The private address is the one of your computer on your local network. The public address is the one of your connection, seen by websites. With a VPN, it is the one of the VPN.

To know the public address, a computer outside your network has to be asked. Atelier therefore asks you before the first request. You can change your mind in **Settings**, with **Ask for the public IP address**. A scene received from someone else cannot decide it for you. The address is never written to a project, but it can be read on a screenshot of your desktop.

## What has been tried

Readings were tried for real on an Intel processor with its `i915` graphics. AMD cards, separate Intel cards and NVIDIA cards were checked with simulated files and a simulated library, from the documentation of the kernel and of NVIDIA. If a value looks wrong on yours, say so with the name of the card and its driver.

## References

- Linux: [amdgpu, load and memory](https://docs.kernel.org/gpu/amdgpu/driver-misc.html), [amdgpu, sensors](https://docs.kernel.org/gpu/amdgpu/thermal.html), [i915](https://kernel.org/doc/Documentation/ABI/testing/sysfs-driver-intel-i915-hwmon), [xe](https://kernel.org/doc/Documentation/ABI/testing/sysfs-driver-intel-xe-hwmon), [use by each program](https://docs.kernel.org/gpu/drm-usage-stats.html), [coretemp](https://www.kernel.org/doc/Documentation/hwmon/coretemp.rst), [k10temp](https://www.kernel.org/doc/Documentation/hwmon/k10temp.rst)
- NVIDIA: [NVML, queries](https://docs.nvidia.com/deploy/nvml-api/api/group__nvmlDeviceQueries.html)
