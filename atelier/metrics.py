"""Local Linux measurements for scene bindings. Reads /proc and /sys, runs no command."""

import os
import time
from pathlib import Path

GIB = 1 << 30
# Label, unit, default input range.
METRICS = {
    "cpu.load": ("Processor load", "%", 0, 100),
    "cpu.temp": ("Processor temperature", "°C", 30, 95),
    "cpu.freq": ("Processor frequency", "MHz", 400, 5000),
    "memory.used": ("Memory used", "%", 0, 100),
    "memory.free": ("Memory available", "GiB", 0, 16),
    "battery.charge": ("Battery charge", "%", 0, 100),
    "battery.time": ("Battery time left", "h", 0, 10),
    "battery.charging": ("Battery charging (0 or 1)", "", 0, 1),
    "gpu.load": ("Graphics load", "%", 0, 100),
    "gpu.temp": ("Graphics temperature", "°C", 30, 95),
    "gpu.memory": ("Graphics memory used", "%", 0, 100),
    "disk.used": ("System disk used", "%", 0, 100),
    "disk.free": ("System disk available", "GiB", 0, 500),
    "net.down": ("Network download", "KiB/s", 0, 2048),
    "net.up": ("Network upload", "KiB/s", 0, 2048),
    "wifi.signal": ("Wi-Fi signal", "%", 0, 100),
    "time.hour": ("Hour (12 h dial)", "h", 0, 12),
    "time.minute": ("Minute", "min", 0, 60),
    "time.second": ("Second", "s", 0, 60),
    "time.day": ("Day of the month", "", 1, 31),
    "uptime": ("Uptime", "h", 0, 24),
}


def read(path):
    return path.read_text().strip()


def number(path):
    return float(read(path))


def percent(part, whole):
    return max(0.0, min(100.0, 100 * part / whole))


class Sampler:
    """Sample only the requested measurements. None means the sensor is unavailable."""

    def __init__(self, root=Path("/"), clock=time.monotonic, now=time.localtime):
        self.root = Path(root)
        self.clock, self.now = clock, now
        self.cpu = self.net = None

    def sample(self, names):
        values = {}
        for name in names:
            method = getattr(self, name.replace(".", "_"))
            try:
                values[name] = method()
            except (OSError, ValueError, IndexError, KeyError, ZeroDivisionError):
                values[name] = None
        return values

    def prime(self):
        """Take the first reading of the counters measured as a difference."""
        self.sample(("cpu.load", "net.down"))

    # Processor

    def cpu_load(self):
        with (self.root / "proc/stat").open() as stream:
            fields = [int(x) for x in stream.readline().split()[1:9]]
        last, self.cpu = self.cpu, (sum(fields), fields[3] + fields[4], None)
        if last is None:
            return None
        total = self.cpu[0] - last[0]
        # Two reads within the same kernel tick keep the previous measurement.
        load = percent(total - (self.cpu[1] - last[1]), total) if total > 0 else last[2]
        self.cpu = (*self.cpu[:2], load)
        return load

    def cpu_temp(self):
        ranks = []
        for folder in (self.root / "sys/class/hwmon").glob("*"):
            try:
                driver = read(folder / "name")
            except OSError:
                continue
            if driver not in ("coretemp", "k10temp", "zenpower", "cpu_thermal", "k8temp"):
                continue
            for sensor in folder.glob("temp*_input"):
                try:
                    title = read(sensor.with_name(sensor.name.replace("_input", "_label"))).lower()
                except OSError:
                    title = ""
                rank = 2 if title.startswith("package") or title == "tdie" else 1 if title == "tctl" else 0
                try:
                    ranks.append((rank, number(sensor) / 1000))
                except (OSError, ValueError):
                    continue
        if not ranks:
            for zone in (self.root / "sys/class/thermal").glob("thermal_zone*"):
                if read(zone / "type") in ("x86_pkg_temp", "cpu-thermal", "cpu_thermal"):
                    ranks.append((0, number(zone / "temp") / 1000))
        ranks = [entry for entry in ranks if -40 <= entry[1] <= 150]
        return max(ranks)[1] if ranks else None

    def cpu_freq(self):
        cores = list((self.root / "sys/devices/system/cpu").glob("cpu[0-9]*/cpufreq/scaling_cur_freq"))
        return sum(map(number, cores)) / len(cores) / 1000

    # Memory and disk

    def meminfo(self):
        rows = read(self.root / "proc/meminfo").splitlines()
        return {row.split(":")[0]: int(row.split()[1]) * 1024 for row in rows}

    def memory_used(self):
        info = self.meminfo()
        return percent(info["MemTotal"] - info["MemAvailable"], info["MemTotal"])

    def memory_free(self):
        return self.meminfo()["MemAvailable"] / GIB

    def disk_used(self):
        info = os.statvfs(self.root)
        used = info.f_blocks - info.f_bfree
        return percent(used, used + info.f_bavail)

    def disk_free(self):
        info = os.statvfs(self.root)
        return info.f_bavail * info.f_frsize / GIB

    # Battery. Mice and headsets declare the Device scope.

    def battery(self):
        for supply in sorted((self.root / "sys/class/power_supply").glob("*")):
            try:
                if read(supply / "type") != "Battery":
                    continue
            except OSError:
                continue
            scope = supply / "scope"
            if not scope.exists() or read(scope) != "Device":
                return supply
        raise ValueError("no battery")

    def battery_charge(self):
        return max(0.0, min(100.0, number(self.battery() / "capacity")))

    def battery_charging(self):
        return float(read(self.battery() / "status") == "Charging")

    def battery_time(self):
        folder = self.battery()
        if read(folder / "status") != "Discharging":
            return None
        for stock, flow in (("energy_now", "power_now"), ("charge_now", "current_now")):
            if (folder / stock).exists() and (folder / flow).exists():
                return number(folder / stock) / abs(number(folder / flow))
        return None

    # Graphics. The kernel exposes these files for amdgpu only.

    def gpu(self):
        for busy in sorted((self.root / "sys/class/drm").glob("card[0-9]*/device/gpu_busy_percent")):
            return busy.parent
        raise ValueError("no graphics sensor")

    def gpu_load(self):
        return number(self.gpu() / "gpu_busy_percent")

    def gpu_temp(self):
        return number(next(iter(sorted(self.gpu().glob("hwmon/hwmon*/temp1_input"))), self.root / "none")) / 1000

    def gpu_memory(self):
        folder = self.gpu()
        return percent(number(folder / "mem_info_vram_used"), number(folder / "mem_info_vram_total"))

    # Network interface of the default route

    def route(self):
        routes = []
        for row in read(self.root / "proc/net/route").splitlines()[1:]:
            cells = row.split()
            if cells[1] == cells[7] == "00000000" and int(cells[3], 16) & 1:
                routes.append((int(cells[6]), cells[0]))
        return min(routes)[1]

    def traffic(self):
        name, now = self.route(), self.clock()
        last = self.net
        # Download and upload share one reading per sampling pass.
        if last and last[0] == name and now - last[1] < 0.2:
            return last[3]
        folder = self.root / "sys/class/net" / name / "statistics"
        counters = number(folder / "rx_bytes"), number(folder / "tx_bytes")
        rates = None
        if last and last[0] == name:
            rates = tuple(max(0, new - old) / 1024 / (now - last[1]) for new, old in zip(counters, last[2]))
        self.net = (name, now, counters, rates)
        return rates

    def net_down(self):
        rates = self.traffic()
        return rates and rates[0]

    def net_up(self):
        rates = self.traffic()
        return rates and rates[1]

    def wifi_signal(self):
        for row in read(self.root / "proc/net/wireless").splitlines()[2:]:
            return percent(float(row.split()[2]), 70)
        return None

    # Clock

    def time_hour(self):
        t = self.now()
        return t.tm_hour % 12 + t.tm_min / 60 + t.tm_sec / 3600

    def time_minute(self):
        t = self.now()
        return t.tm_min + t.tm_sec / 60

    def time_second(self):
        return float(self.now().tm_sec)

    def time_day(self):
        return float(self.now().tm_mday)

    def uptime(self):
        return float(read(self.root / "proc/uptime").split()[0]) / 3600
