"""Measurements for scene bindings, from /proc and /sys. Only Updates runs a command. Only the weather
and the public address use the network.

A source is a measurement such as cpu.load, or one element of it such as cpu.load:3."""

import fcntl
import os
import re
import socket
import struct
import subprocess
import threading
import time
from pathlib import Path

import drivers
import drm
import media
import nvidia
import online
import sandbox
import weather
from language import decimal, tr

HOST_SYSTEM = "run/host/os-release"  # a file of the computer that Flatpak shows, on its system disk
GIB = 1 << 30
MIB = 1 << 20
# Label, unit, default input range.
METRICS = {
    "cpu.load": ("Processor load", "%", 0, 100),
    "cpu.temp": ("Processor temperature", "°C", 30, 95),
    "cpu.freq": ("Processor frequency", "MHz", 400, 5000),
    "cpu.power": ("Processor power", "W", 0, 100),
    "cpu.average": ("Load average, 1 min", "", 0, 8),
    "cpu.pressure": ("Processor waiting time", "%", 0, 100),
    "memory.used": ("Memory used", "%", 0, 100),
    "memory.free": ("Memory available", "GiB", 0, 16),
    "memory.cache": ("File cache", "GiB", 0, 16),
    "memory.swap": ("Swap used", "%", 0, 100),
    "memory.pressure": ("Memory waiting time", "%", 0, 100),
    "battery.charge": ("Battery charge", "%", 0, 100),
    "battery.time": ("Battery time left", "h", 0, 10),
    "battery.charging": ("Battery charging (0 or 1)", "", 0, 1),
    "battery.power": ("Battery power", "W", 0, 60),
    "gpu.load": ("Graphics load", "%", 0, 100),
    "gpu.active": ("Graphics awake time", "%", 0, 100),
    "gpu.temp": ("Graphics temperature", "°C", 30, 95),
    "gpu.memory": ("Graphics memory used", "%", 0, 100),
    "gpu.freq": ("Graphics frequency", "MHz", 0, 2500),
    "gpu.power": ("Graphics power", "W", 0, 200),
    "gpu.fan": ("Graphics fan", "rpm", 0, 4000),
    "disk.used": ("System disk used", "%", 0, 100),
    "disk.free": ("System disk available", "GiB", 0, 500),
    "disk.read": ("Disk read", "MiB/s", 0, 200),
    "disk.write": ("Disk write", "MiB/s", 0, 200),
    "disk.busy": ("Disk activity", "%", 0, 100),
    "disk.pressure": ("Disk waiting time", "%", 0, 100),
    "net.down": ("Network download", "KiB/s", 0, 2048),
    "net.up": ("Network upload", "KiB/s", 0, 2048),
    "net.received": ("Received since startup", "GiB", 0, 50),
    "net.sent": ("Sent since startup", "GiB", 0, 50),
    "wifi.signal": ("Wi-Fi signal", "%", 0, 100),
    "sensor.temp": ("Temperature sensor", "°C", 20, 100),
    "sensor.fan": ("Fan speed", "rpm", 0, 5000),
    "sensor.volt": ("Voltage", "V", 0, 20),
    "time.hour": ("Hour (12 h dial)", "h", 0, 12),
    "time.clock": ("Time of day (24 h)", "h", 0, 24),
    "time.minute": ("Minute", "min", 0, 60),
    "time.second": ("Second", "s", 0, 60),
    "time.day": ("Day of the month", "", 1, 31),
    "uptime": ("Uptime", "h", 0, 720),
    "process.count": ("Running processes", "", 0, 500),
    "system.failed": ("Failed services", "", 0, 5),
    "system.updates": ("Available updates", "", 0, 50),
    "weather.temp": ("Outdoor temperature", "°C", -10, 40),
    "weather.feels": ("Feels like", "°C", -10, 40),
    "weather.high": ("Highest today", "°C", -10, 40),
    "weather.low": ("Lowest today", "°C", -10, 40),
    "weather.humidity": ("Humidity", "%", 0, 100),
    "weather.rain": ("Chance of rain", "%", 0, 100),
    "weather.wind": ("Wind", "km/h", 0, 100),
    "media.progress": ("Track progress", "%", 0, 100),
    "media.playing": ("Music playing (0 or 1)", "", 0, 1),
}
# Readings shown as text, for the Text object only.
TEXTS = {
    "process.cpu": "Busiest program",
    "process.memory": "Largest program",
    "net.address": "Private IP address",
    "net.public": "Public IP address",
    "system.host": "Computer name",
    "system.name": "System version",
    "system.kernel": "Kernel version",
    "weather.sky": "Weather",
    "weather.icon": "Weather symbol",
    "weather.city": "Weather city",
    "media.title": "Track title",
    "media.artist": "Track artist",
}
# Measurements that can follow one element. Without an element, Atelier chooses or adds them up.
ITEMS = {
    **dict.fromkeys(("cpu.load", "cpu.freq"), "core"),
    **dict.fromkeys(("disk.used", "disk.free"), "mount"),
    **dict.fromkeys(("disk.read", "disk.write", "disk.busy"), "disk"),
    **dict.fromkeys(("net.down", "net.up", "net.received", "net.sent", "net.address"), "interface"),
    **dict.fromkeys(("gpu.load", "gpu.active", "gpu.temp", "gpu.memory", "gpu.freq", "gpu.power", "gpu.fan"), "card"),
    **dict.fromkeys(("process.cpu", "process.memory"), "rank"),
    "sensor.temp": "temp", "sensor.fan": "fan", "sensor.volt": "in",
}
# Sources of the first animated projects. Any other one needs a newer Atelier.
FIRST = {"cpu.load", "cpu.temp", "cpu.freq", "memory.used", "memory.free", "battery.charge", "battery.time",
         "battery.charging", "gpu.load", "gpu.temp", "gpu.memory", "disk.used", "disk.free", "net.down", "net.up",
         "wifi.signal", "time.hour", "time.minute", "time.second", "time.day", "uptime"}
# Sources added after 1.3.1.
LATER = {"system.updates": "1.5.2", "time.clock": "1.11.0", **dict.fromkeys(("cpu.power", "gpu.fan", "net.public"), "1.12.1"),
         **{name: "1.6.0" for name in (*METRICS, *TEXTS) if name.startswith(("weather.", "media."))}}
# Measured as a difference: the first reading gives no value.
COUNTERS = {"cpu.load", "gpu.active", "disk.read", "disk.write", "disk.busy", "net.down", "net.up", "process.cpu"}
RANKS = 5
SCALES = {"temp": 1000, "fan": 1, "in": 1000}


def split(source):
    name, _, item = source.partition(":")
    return name, item


def valid(source):
    """A known measurement, with a printable element name where one is accepted."""
    if not isinstance(source, str):
        return False
    name, colon, item = source.partition(":")
    return (name in METRICS or name in TEXTS) and (
        not colon or name in ITEMS and 0 < len(item) <= 120 and item.isprintable())


def is_text(source):
    return split(source)[0] in TEXTS


def unit(source):
    return "" if is_text(source) else METRICS[split(source)[0]][1]


def item_label(source):
    name, item = split(source)
    kind = ITEMS.get(name)
    if kind == "card":
        return drivers.card(item)
    if name.startswith("sensor."):
        return drivers.sensor(item)
    return {"core": "CPU ", "rank": "#"}.get(kind, "") + item


def label(source):
    name, item = split(source)
    title = tr(TEXTS[name] if name in TEXTS else METRICS[name][0])
    if name in ("disk.used", "disk.free") and item:
        title = tr("Disk used" if name == "disk.used" else "Disk available")
    return title + " · " + item_label(source) if item else title


def read(path):
    return path.read_text().strip()


def number(path):
    return float(read(path))


def percent(part, whole):
    return max(0.0, min(100.0, 100 * part / whole))


def clean(text):
    return "".join(c for c in text if c.isprintable())[:80]


def numbered(pairs):
    """Unique names, in order: nvme, nvme #2."""
    found = {}
    for name, value in pairs:
        unique, n = name, 1
        while unique in found:
            n += 1
            unique = f"{name} #{n}"
        found[unique] = value
    return found


class Updates:
    """Count the packages apt would upgrade, in the background and only after a change on the system."""
    WATCHED = ("var/lib/dpkg/status", "var/lib/apt/lists")
    COMMAND = ("nice", "-n", "19", "apt-get", "-s", "-q", "-o", "Debug::NoLocking=1", "dist-upgrade")
    PAUSE = 60  # seconds between two counts, while packages are being installed

    def __init__(self, root, clock):
        self.root, self.clock = root, clock
        self.known = self.seen = self.started = self.thread = None

    def count(self):
        """The last known number. None before the first answer and without apt."""
        stamp = tuple((self.root / path).stat().st_mtime_ns for path in self.WATCHED)
        running = self.thread and self.thread.is_alive()
        if stamp != self.seen and not running and (self.started is None or self.clock() - self.started >= self.PAUSE):
            self.seen, self.started = stamp, self.clock()
            self.thread = threading.Thread(target=self.refresh, daemon=True)
            self.thread.start()
        return self.known

    def refresh(self):
        try:
            self.known = float(self.parse(self.ask()))
        except (OSError, subprocess.SubprocessError):
            self.known = None

    def ask(self):
        """Simulate the upgrade. This needs no right, takes no lock and changes nothing."""
        return subprocess.run(self.COMMAND, env={**os.environ, "LC_ALL": "C"}, stdin=subprocess.DEVNULL, check=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, timeout=60).stdout

    @staticmethod
    def parse(text):
        """Inst name [installed version] (new version …). A package without the brackets is an addition."""
        return len(re.findall(r"^Inst \S+ \[", text, re.M))


class Sampler:
    """Sample only the requested measurements. None means the sensor is unavailable."""

    def __init__(self, root=Path("/"), clock=time.monotonic, now=time.localtime):
        self.root = Path(root)
        # Flatpak shows the sensors of the computer, but not its programs or its folders.
        self.live = self.root == Path("/")  # not a copy made for a test
        self.boxed = sandbox.ACTIVE and self.live
        self.clock, self.now = clock, now
        self.ticks, self.rates, self.usage = {}, {}, None
        self.pass_ = None
        self.sensors_seen = {}
        self.updates = Updates(self.root, clock)
        self.graphics_use = drm.Usage(self.root / "proc", clock)
        self.waiting = False  # a counter has given its first reading

    def sample(self, names):
        self.pass_ = {}
        values = {}
        for source in names:
            name, item = split(source)
            family, _, key = name.partition(".")
            try:
                if family in ("weather", "media"):
                    values[source] = getattr(self, family)(key)
                    continue
                method = getattr(self, name.replace(".", "_"))
                values[source] = method(item) if item else method()
            except (OSError, ValueError, IndexError, KeyError, ZeroDivisionError):
                values[source] = None
        self.pass_ = None
        return values

    def prime(self, names=("cpu.load", "net.down", "net.up")):
        """Take the first reading of the counters measured as a difference."""
        self.sample(names)

    def once(self, key, function):
        """Share one reading between the measurements of a sampling pass."""
        if self.pass_ is None:
            return function()
        if key not in self.pass_:
            self.pass_[key] = function()
        return self.pass_[key]

    def rate(self, key, value, turn=0):
        """Increase per second since the previous pass. turn is where the counter starts again."""
        now, last = self.clock(), self.rates.get(key)
        if last and now - last[0] < 0.2:
            return last[2]
        speed = max(0, value - last[1] + (turn if last[1] > value else 0)) / (now - last[0]) if last else None
        self.waiting |= speed is None
        self.rates[key] = now, value, speed
        return speed

    def available(self, source):
        """Whether this computer gives the measurement, now or in a moment."""
        name = split(source)[0]
        if name == "process.cpu":
            return bool(self.pids())
        if name in COUNTERS:  # a rate needs two readings, so its device is enough
            return bool(self.items(source))
        if name.startswith("weather."):
            return self.live and weather.place() is not None
        if name == "net.public":
            return self.live and online.allowed()
        if name.startswith("media."):
            return self.live
        self.waiting = False
        return self.sample([source])[source] is not None or self.waiting

    def items(self, source):
        """Elements of this computer for a measurement."""
        kind = ITEMS.get(split(source)[0])
        try:
            if kind == "core":
                return sorted((name[3:] for name in self.stat() if name != "cpu"), key=int)
            if kind == "mount":
                return list(self.mounts())
            if kind == "disk":
                return sorted(self.disks())
            if kind == "interface":
                return self.interfaces()
            if kind == "card":
                return list(self.cards())
            if kind == "rank":
                return [str(n + 1) for n in range(RANKS)]
            return list(self.sensors(kind)) if kind else []
        except (OSError, ValueError, IndexError):
            return []

    def top(self, source):
        """Largest value this computer can reach, when it is known."""
        name, item = split(source)
        try:
            if name in ("memory.free", "memory.cache"):
                return max(1, round(self.meminfo()["MemTotal"] / GIB))
            if name == "disk.free":
                info = os.statvfs(self.mount(item))
                return max(1, round(info.f_blocks * info.f_frsize / GIB))
            if name == "cpu.average":
                return len(self.stat()) - 1
        except (OSError, ValueError, IndexError, KeyError):
            pass
        return None

    # Processor

    def stat(self):
        rows = {}
        with (self.root / "proc/stat").open() as stream:
            for row in stream:
                if not row.startswith("cpu"):
                    break
                name, *fields = row.split()
                rows[name] = [int(x) for x in fields[:8]]
        return rows

    def cpu_load(self, core=""):
        name = "cpu" + core
        fields = self.once("stat", self.stat)[name]
        last, now = self.ticks.get(name), (sum(fields), fields[3] + fields[4])
        load = None
        if last:
            total = now[0] - last[0]
            # Two reads within the same kernel tick keep the previous measurement.
            load = percent(total - (now[1] - last[1]), total) if total > 0 else last[2]
        self.ticks[name] = (*now, load)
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

    def cpu_freq(self, core=""):
        base = self.root / "sys/devices/system/cpu"
        if core:
            if core not in self.items("cpu.freq"):
                raise KeyError(core)
            return number(base / f"cpu{core}/cpufreq/scaling_cur_freq") / 1000
        cores = list(base.glob("cpu[0-9]*/cpufreq/scaling_cur_freq"))
        return sum(map(number, cores)) / len(cores) / 1000

    def cpu_power(self):
        """Whole processors, from the energy counters of Intel and AMD. Linux keeps them for the administrator."""
        total = 0
        for zone in sorted((self.root / "sys/class/powercap").glob("intel-rapl:[0-9]*")):
            if read(zone / "name").startswith("package"):
                power = self.rate(("energy", zone.name), number(zone / "energy_uj"), number(zone / "max_energy_range_uj"))
                total = None if power is None or total is None else total + power / 1e6
        return total or None

    def cpu_average(self):
        return float(read(self.root / "proc/loadavg").split()[0])

    def pressure(self, name):
        """Share of the last ten seconds during which at least one program waited."""
        head = read(self.root / "proc/pressure" / name).split()
        return float(head[1].removeprefix("avg10="))

    def cpu_pressure(self):
        return self.pressure("cpu")

    # Memory

    def meminfo(self):
        rows = read(self.root / "proc/meminfo").splitlines()
        return {row.split(":")[0]: int(row.split()[1]) * 1024 for row in rows}

    def memory(self):
        return self.once("memory", self.meminfo)

    def memory_used(self):
        info = self.memory()
        return percent(info["MemTotal"] - info["MemAvailable"], info["MemTotal"])

    def memory_free(self):
        return self.memory()["MemAvailable"] / GIB

    def memory_cache(self):
        info = self.memory()
        return (info["Cached"] + info["Buffers"] + info["SReclaimable"] - info["Shmem"]) / GIB

    def memory_swap(self):
        info = self.memory()
        return percent(info["SwapTotal"] - info["SwapFree"], info["SwapTotal"])

    def memory_pressure(self):
        return self.pressure("memory")

    # Disks. A name from a shared project is only looked up in these lists, never opened as a path.

    def mounts(self):
        """Folders of the local disks. A network share could block the measurements."""
        if self.boxed:
            return {}
        found = {}
        for row in read(self.root / "proc/self/mounts").splitlines():
            device, folder, kind = row.split()[:3]
            if (not device.startswith("/dev/") and kind != "zfs") or kind == "squashfs" or device in found.values():
                continue
            folder = re.sub(r"\\([0-7]{3})", lambda code: chr(int(code[1], 8)), folder)
            if folder.isprintable() and (self.root / folder.lstrip("/")).is_dir():
                found[folder] = device
        return found

    def mount(self, item):
        if not item:
            return self.root / HOST_SYSTEM if self.boxed else self.root
        if item not in self.once("mounts", self.mounts):
            raise KeyError(item)
        return self.root / item.lstrip("/")

    def disk_used(self, item=""):
        info = os.statvfs(self.mount(item))
        used = info.f_blocks - info.f_bfree
        return percent(used, used + info.f_bavail)

    def disk_free(self, item=""):
        info = os.statvfs(self.mount(item))
        return info.f_bavail * info.f_frsize / GIB

    def disks(self):
        """Bytes read, bytes written and busy milliseconds of each physical disk."""
        found = {}
        for row in read(self.root / "proc/diskstats").splitlines():
            cells = row.split()
            if (self.root / "sys/block" / cells[2] / "device").exists():
                found[cells[2]] = int(cells[5]) * 512, int(cells[9]) * 512, int(cells[12])
        return found

    def disk(self, item, column):
        disks = self.once("disks", self.disks)
        names = [item] if item else list(disks)
        speeds = [self.rate((name, column), disks[name][column]) for name in names]
        return None if not speeds or None in speeds else speeds

    def disk_read(self, item=""):
        speeds = self.disk(item, 0)
        return speeds and sum(speeds) / MIB

    def disk_write(self, item=""):
        speeds = self.disk(item, 1)
        return speeds and sum(speeds) / MIB

    def disk_busy(self, item=""):
        speeds = self.disk(item, 2)
        return speeds and percent(max(speeds), 1000)

    def disk_pressure(self):
        return self.pressure("io")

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

    def battery_power(self):
        folder = self.battery()
        if (folder / "power_now").exists():
            return abs(number(folder / "power_now")) / 1e6
        return abs(number(folder / "current_now") * number(folder / "voltage_now")) / 1e12

    # Graphics. The kernel files depend on the driver. NVIDIA has its own library.

    def cards(self):
        found = []
        for card in sorted((self.root / "sys/class/drm").glob("card[0-9]*")):
            if "-" not in card.name:
                driver = card / "device/driver"
                found.append((driver.resolve().name if driver.exists() else card.name, card))
        cards = numbered((name, card) for name, card in found if not name.startswith("nvidia"))
        if self.live and nvidia.present():
            cards.update(numbered(("nvidia", index) for index in range(nvidia.count())))
        return cards

    @staticmethod
    def card_asleep(card):
        """Like NVIDIA, some AMD cards wake up when a sensor is read."""
        state = card / "device/power/runtime_status"
        return state.exists() and read(state) == "suspended"

    def graphics(self, item, key, function=None):
        """First answer among the cards, or the answer of the chosen one."""
        cards = self.once("cards", self.cards)
        for name in [item] if item else cards:
            card = cards[name]
            try:
                if not isinstance(card, int) and self.card_asleep(card):
                    continue
                value = nvidia.read(key, card) if isinstance(card, int) else function(card) if function else None
            except (OSError, ValueError, IndexError, ZeroDivisionError):
                continue
            if value is not None:
                return value
        return None

    @staticmethod
    def first(folder, *patterns):
        for pattern in patterns:
            for path in sorted(folder.glob(pattern)):
                return number(path)
        raise ValueError("no graphics sensor")

    def gpu_load(self, item=""):
        """AMD and NVIDIA give the whole card. For Intel, it is the work of the programs that can be read."""
        def load(card):
            try:
                return number(card / "device/gpu_busy_percent")
            except OSError:
                if self.boxed:  # only the programs of the Flatpak can be seen
                    raise
                device = (card / "device").resolve().name
                used = self.graphics_use.load(device)
                self.waiting |= used is None and self.graphics_use.counted(device)
                return used
        return self.graphics(item, "load", load)

    def gpu_active(self, item=""):
        """Intel only: share of the time spent out of the idle state."""
        def active(card):
            idle = self.first(card, "gt/gt0/rc6_residency_ms", "device/tile0/gt0/gtidle/idle_residency_ms")
            speed = self.rate((card.name, "idle"), idle)
            return None if speed is None else 100 - percent(speed, 1000)
        return self.graphics(item, "", active)

    def gpu_temp(self, item=""):
        """The chip is the first sensor of AMD and i915, the second one of xe."""
        return self.graphics(item, "temp", lambda card: self.first(
            card, "device/hwmon/hwmon*/temp1_input", "device/hwmon/hwmon*/temp2_input") / 1000)

    def gpu_memory(self, item=""):
        return self.graphics(item, "memory", lambda card: percent(
            number(card / "device/mem_info_vram_used"), number(card / "device/mem_info_vram_total")))

    def gpu_freq(self, item=""):
        def frequency(card):
            try:
                return self.first(card, "device/hwmon/hwmon*/freq1_input") / 1e6
            except ValueError:
                return self.first(card, "gt/gt0/rps_act_freq_mhz", "gt_act_freq_mhz", "device/tile0/gt0/freq0/act_freq")
        return self.graphics(item, "freq", frequency)

    def gpu_power(self, item=""):
        """Intel only counts the energy: of the whole card, else of its chip."""
        def power(card):
            try:
                return self.first(card, "device/hwmon/hwmon*/power1_average", "device/hwmon/hwmon*/power1_input") / 1e6
            except ValueError:
                energy = self.first(card, "device/hwmon/hwmon*/energy1_input", "device/hwmon/hwmon*/energy2_input")
                speed = self.rate((card.name, "energy"), energy)
                return None if speed is None else speed / 1e6
        return self.graphics(item, "power", power)

    def gpu_fan(self, item=""):
        return self.graphics(item, "fan", lambda card: self.first(card, "device/hwmon/hwmon*/fan1_input"))

    # Network. The default route chooses the interface.

    def route(self):
        routes = []
        for row in read(self.root / "proc/net/route").splitlines()[1:]:
            cells = row.split()
            if cells[1] == cells[7] == "00000000" and int(cells[3], 16) & 1:
                routes.append((int(cells[6]), cells[0]))
        return min(routes)[1]

    def interfaces(self):
        return sorted(path.name for path in (self.root / "sys/class/net").glob("*")
                      if path.name != "lo" and (path / "statistics").is_dir())

    def interface(self, item):
        if not item:
            return self.once("route", self.route)
        if item not in self.once("interfaces", self.interfaces):
            raise KeyError(item)
        return item

    def traffic(self, item, name):
        interface = self.interface(item)
        return interface, number(self.root / "sys/class/net" / interface / "statistics" / name)

    def net_rate(self, item, name):
        interface, count = self.traffic(item, name)
        speed = self.rate((interface, name), count)
        return None if speed is None else speed / 1024

    def net_down(self, item=""):
        return self.net_rate(item, "rx_bytes")

    def net_up(self, item=""):
        return self.net_rate(item, "tx_bytes")

    def net_received(self, item=""):
        return self.traffic(item, "rx_bytes")[1] / GIB

    def net_sent(self, item=""):
        return self.traffic(item, "tx_bytes")[1] / GIB

    def net_address(self, item=""):
        return self.address(self.interface(item))

    def net_public(self):
        """None outside the real computer, so that a test never asks for it."""
        return PUBLIC.read() if self.live else None

    def network(self):
        """What changes with the connection: its interface and its private address."""
        try:
            interface = self.route()
            return interface, self.address(interface)
        except (OSError, ValueError, IndexError):
            return None

    @staticmethod
    def address(interface):
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as link:
            answer = fcntl.ioctl(link, 0x8915, struct.pack("256s", interface.encode()[:15]))  # SIOCGIFADDR
        return socket.inet_ntoa(answer[20:24])

    def wifi_signal(self):
        for row in read(self.root / "proc/net/wireless").splitlines()[2:]:
            return percent(float(row.split()[2]), 70)
        return None

    # Every sensor declared by the kernel. Folder numbers change at each startup, names do not.

    def sensors(self, kind):
        seen = self.sensors_seen.get(kind)
        if seen and self.clock() - seen[0] < 30:
            return seen[1]
        found = []
        folders = sorted((self.root / "sys/class/hwmon").glob("*"), key=lambda path: str(path.resolve()))
        for folder in folders:
            try:
                driver = read(folder / "name")
            except OSError:
                continue
            for path in sorted(folder.glob(kind + "[0-9]*_input"),
                               key=lambda path: int(re.sub(r"\D", "", path.name.split("_")[0]) or 0)):
                try:
                    title = read(path.with_name(path.name.replace("_input", "_label")))
                except OSError:
                    title = path.name.replace("_input", "")
                found.append((clean(driver + "/" + title), path))
        self.sensors_seen[kind] = self.clock(), numbered(found)
        return self.sensors_seen[kind][1]

    def sensor(self, kind, item):
        sensors = self.sensors(kind)
        return number(sensors[item]) / SCALES[kind]

    def highest(self, kind):
        values = []
        for item in self.sensors(kind):
            try:
                values.append(self.sensor(kind, item))
            except (OSError, ValueError):
                continue
        return max((value for value in values if value <= (150 if kind == "temp" else 1e6)), default=None)

    def sensor_temp(self, item=""):
        return self.sensor("temp", item) if item else self.highest("temp")

    def sensor_fan(self, item=""):
        return self.sensor("fan", item) if item else self.highest("fan")

    def sensor_volt(self, item=""):
        return self.sensor("in", item or next(iter(self.sensors("in")), ""))

    # Programs. Processes with the same name count as one program.

    def pids(self):
        if self.boxed:
            return []  # only the programs of the application are visible
        return [name for name in os.listdir(self.root / "proc") if name.isdigit()]

    def process_count(self):
        return float(len(self.once("pids", self.pids))) or None

    def programs(self, read_one):
        found = {}
        for pid in self.once("pids", self.pids):
            try:
                name, amount = read_one(self.root / "proc" / pid)
            except (OSError, ValueError, IndexError):
                continue  # it has just ended
            found[pid] = clean(name), amount
        return found

    def work(self):
        """Processor time of each program since the previous pass."""
        def one(folder):
            head, _, tail = (folder / "stat").read_text(errors="replace").rpartition(")")
            fields = tail.split()
            return head.partition("(")[2], (int(fields[11]) + int(fields[12]), fields[19])
        now = self.programs(one)
        total = sum(self.once("stat", self.stat)["cpu"])
        last, self.usage = self.usage, (total, now)
        if not last or total <= last[0]:
            return None
        used = {}
        for pid, (name, (ticks, start)) in now.items():
            old = last[1].get(pid)
            before = old[1][0] if old and old[1][1] == start else 0
            used[name] = used.get(name, 0) + max(0, ticks - before)
        return {name: 100 * ticks / (total - last[0]) for name, ticks in used.items()}

    def weight(self):
        """Memory of each program, without the part shared with others."""
        def one(folder):
            fields = (folder / "statm").read_text().split()
            return read(folder / "comm"), int(fields[1]) - int(fields[2])
        page, used = os.sysconf("SC_PAGE_SIZE"), {}
        for name, pages in self.programs(one).values():
            used[name] = used.get(name, 0) + pages * page
        return used

    @staticmethod
    def ranked(used, rank):
        if not used or not rank.isdigit() or not 1 <= int(rank) <= RANKS:
            return None
        return sorted(used.items(), key=lambda entry: (-entry[1], entry[0]))[int(rank) - 1]

    def process_cpu(self, rank="1"):
        entry = self.ranked(self.once("work", self.work), rank)
        return entry and f"{entry[0]} · {decimal(entry[1], 0)} %"

    def process_memory(self, rank="1"):
        entry = self.ranked(self.once("weight", self.weight), rank)
        return entry and f"{entry[0]} · {decimal(entry[1] / GIB, 1)} {tr('GiB')}"

    # System

    def system_host(self):
        return clean(read(self.root / "proc/sys/kernel/hostname"))

    def system_kernel(self):
        return clean(read(self.root / "proc/sys/kernel/osrelease"))

    def system_name(self):
        for row in read(self.root / (HOST_SYSTEM if self.boxed else "etc/os-release")).splitlines():
            if row.startswith("PRETTY_NAME="):
                return clean(row.partition("=")[2].strip("\"'"))
        return None

    def system_failed(self):
        return float(self.failed_units()) if self.live and not self.boxed else None

    def system_updates(self):
        return None if self.boxed else self.updates.count()

    @staticmethod
    def failed_units():
        """Ask systemd for one number over the system bus."""
        from PyQt6.QtDBus import QDBus, QDBusConnection, QDBusMessage
        call = QDBusMessage.createMethodCall("org.freedesktop.systemd1", "/org/freedesktop/systemd1",
                                             "org.freedesktop.DBus.Properties", "Get")
        call.setArguments(["org.freedesktop.systemd1.Manager", "NFailedUnits"])
        answer = QDBusConnection.systemBus().call(call, QDBus.CallMode.Block, 500)
        if answer.type() != QDBusMessage.MessageType.ReplyMessage:
            raise ValueError("systemd did not answer")
        return answer.arguments()[0]

    # Outside

    def weather(self, key):
        found = weather.SERVICE.read() if self.live else None
        return found and found[key]

    def media(self, key):
        if not self.live:
            return None
        found = self.once("media", media.current)
        if key in ("title", "artist"):
            # A blank line looks better on a desktop than a dash.
            return clean(found[key]) if found and found[key] else " " if key == "artist" else tr("Nothing is playing")
        return found and found[key]

    # Clock

    def time_hour(self):
        t = self.now()
        return t.tm_hour % 12 + t.tm_min / 60 + t.tm_sec / 3600

    def time_clock(self):
        t = self.now()
        return t.tm_hour + t.tm_min / 60 + t.tm_sec / 3600

    def time_minute(self):
        t = self.now()
        return t.tm_min + t.tm_sec / 60

    def time_second(self):
        return float(self.now().tm_sec)

    def time_day(self):
        return float(self.now().tm_mday)

    def uptime(self):
        return float(read(self.root / "proc/uptime").split()[0]) / 3600


PUBLIC = online.PublicAddress(Sampler().network)  # shared by every reader of the program
