"""Animations, system measurements and their round trip through the Studio."""

import ctypes
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
import zipfile
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

import drivers
import language
import metrics
import motion
import nvidia
import portable
import scene_store as store
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QColor, QImage
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QPushButton
from scene_actions import Document
from scene_canvas import LIVE_NODE, LIVE_WIDGET, Canvas
from visual_editor import Studio

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from metric_picker import MetricPicker
from model_fixtures import fixtures

META = {"name": "Motion test", "author": "Atelier", "version": "1.0.0", "category": "3D", "description": ""}


def gap(first, second):
    """The largest difference between two pictures. Edges of letters may move by a few levels in 255."""
    if first.size() != second.size():
        return 255
    a, b = (bytes(i.convertToFormat(QImage.Format.Format_RGB32).constBits().asarray(i.width() * i.height() * 4))
            for i in (first, second))
    return max(map(abs, map(int.__sub__, a, b)))


def scene(kind="Cube"):
    data = store.empty()
    data["objects"].append(store.item(kind))
    return data, data["objects"][0]["id"]


class EngineTests(unittest.TestCase):
    def test_reference_fan_speed_follows_processor(self):
        data, fan = scene()
        link = motion.binding("cpu.load", fan, "spin z")
        self.assertEqual((link["out_low"], link["out_high"]), (10, 120))
        data["bindings"].append(link)
        for load, rpm in ((0, 10), (50, 65), (100, 120), (-20, 10), (400, 120)):
            engine = motion.Motion()
            engine.step(data, 0, {link["id"]: 30})
            for _ in range(240):  # ten seconds of smoothing
                before = engine.step(data, 1 / 24, {link["id"]: load})[0]["rz"]
            after = engine.step(data, 0.1, {link["id"]: load})[0]["rz"]
            self.assertAlmostEqual(((after - before) % 360) / 0.1 / 6, rpm, places=2, msg=load)

    def test_smoothing_is_progressive_and_independent_of_frame_rate(self):
        data, uid = scene()
        link = motion.binding("cpu.load", uid, "move x")
        link.update(out_low=0, out_high=100, smooth=1)
        data["bindings"].append(link)
        results = []
        for rate in (10, 60):
            engine = motion.Motion()
            self.assertEqual(engine.step(data, 0, {link["id"]: 0})[0]["x"], 0)
            for _ in range(rate):
                frame = engine.step(data, 1 / rate, {link["id"]: 100})[0]
            results.append(frame["x"])
        self.assertAlmostEqual(results[0], 100 * (1 - math.exp(-1)), places=5)
        self.assertAlmostEqual(*results, places=5)

    def test_missing_sensor_fallback_and_first_sample(self):
        data, uid = scene("Gauge")
        link = motion.binding("gpu.load", uid, "value")
        data["bindings"].append(link)
        engine = motion.Motion()
        self.assertEqual(engine.step(data, 0, {}), [{}])
        self.assertEqual(engine.step(data, 0.1, {link["id"]: None}), [{"missing": True}])
        link["fallback"] = 42
        self.assertEqual(engine.step(data, 0.1, {link["id"]: None}), [{"value": 42}])

    def test_every_preset_moves_then_respects_repetitions(self):
        for kind in motion.ANIMATIONS:
            with self.subTest(kind=kind):
                data, uid = scene()
                entry = motion.animation(kind, uid)
                entry["repeat"] = 2
                data["animations"].append(entry)
                store.validate(data)
                engine = motion.Motion()
                start = engine.step(data, 0, {})
                self.assertNotEqual(engine.step(data, 0.7, {}), start)
                engine.step(data, 500, {})
                end = engine.step(data, 0, {})
                self.assertEqual(engine.step(data, 3.3, {}), end)
        self.assertEqual(motion.Motion().step(scene()[0], 1, {}), [{}])

    def test_direction_orbit_and_fade_values(self):
        data, uid = scene()
        spin = motion.animation("Spin", uid)
        spin["speed"] = -15
        fade = motion.animation("Fade in", uid)
        orbit = motion.animation("Orbit", uid)
        orbit.update(axis="z", amount=40, speed=15, cx=5)
        data["animations"] = [spin, fade, orbit]
        engine = motion.Motion()
        engine.step(data, 0, {})
        frame = engine.step(data, 1, {})[0]
        self.assertAlmostEqual(frame["rz"], 270)
        self.assertAlmostEqual(frame["fade"], 0.5)
        self.assertAlmostEqual(frame["x"], 5)
        self.assertAlmostEqual(frame["y"], 40)
        self.assertEqual(engine.step(data, 9, {})[0]["fade"], 1)

    def test_strict_schema(self):
        data, uid = scene()
        data["animations"].append(motion.animation("Spin", uid))
        data["bindings"].append(motion.binding("cpu.load", uid, "scale"))
        store.validate(data)
        for key, changes in (
            ("animations", {"target": "0" * 32}),
            ("animations", {"kind": "Script"}),
            ("animations", {"speed": float("nan")}),
            ("animations", {"repeat": 1.5}),
            ("animations", {"axis": "w"}),
            ("animations", {"command": "x"}),
            ("animations", {"color": "red"}),
            ("bindings", {"source": "/etc/passwd"}),
            ("bindings", {"source": ["cpu.load"]}),
            ("bindings", {"source": "cpu.load:"}),
            ("bindings", {"source": "memory.used:0"}),
            ("bindings", {"source": "disk.used:" + "a" * 121}),
            ("bindings", {"source": "disk.used:/a\nb"}),
            ("bindings", {"source": "system.host"}),
            ("bindings", {"property": "text"}),
            ("bindings", {"property": "power"}),
            ("bindings", {"in_high": 0}),
            ("bindings", {"out_high": 501}),
            ("bindings", {"fallback": True}),
            ("bindings", {"smooth": -1}),
            ("bindings", {"id": data["animations"][0]["id"]}),
        ):
            bad = deepcopy(data)
            bad[key][0].update(changes)
            with self.subTest(changes=changes), self.assertRaises((ValueError, TypeError)):
                store.validate(bad)

    def test_menus_only_offer_valid_choices(self):
        for kind in store.KINDS:
            if kind == "Image" or kind == "Model":
                continue  # these need an asset
            data, uid = scene(kind)
            data["animations"] = [motion.animation(k, uid) for k in motion.presets_for(kind)]
            data["bindings"] = [motion.binding(source, uid, p) for source in ("net.down:eth0", "system.host")
                                for p in motion.choices(kind, source)]
            self.assertEqual(sorted(link["property"] for link in data["bindings"]), sorted(motion.properties_for(kind)))
            store.validate(data)
            readings = {link["id"]: "debian" if link["property"] == "text" else 512 for link in data["bindings"]}
            motion.Motion().step(data, 0.1, readings)

    def test_chart_records_one_column_per_second(self):
        data, uid = scene("Chart")
        link = motion.binding("cpu.load", uid, "value")
        link["smooth"] = 0
        data["bindings"].append(link)
        engine = motion.Motion()
        for load in (10, 20, 30):
            for _ in range(10):
                frame = engine.step(data, 0.1, {link["id"]: load})[0]
        columns = frame["text"].split(",")
        self.assertEqual(len(columns), motion.HISTORY)
        self.assertLessEqual(3, sum(c != "0" for c in columns))


class MetricTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.now = 0
        self.sampler = metrics.Sampler(self.root, clock=lambda: self.now,
                                       now=lambda: time.struct_time((2026, 12, 24, 15, 30, 0, 3, 358, 0)))

    def put(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(str(text) + "\n")

    def test_empty_machine_reports_every_sensor_unavailable(self):
        values = self.sampler.sample(metrics.METRICS)
        self.assertEqual(values.keys(), metrics.METRICS.keys())
        always = {"time.hour", "time.clock", "time.minute", "time.second", "time.day", "disk.used", "disk.free"}
        self.assertEqual({k for k, v in values.items() if v is not None}, always)

    def test_processor_memory_clock(self):
        self.put("proc/stat", "cpu 100 0 100 700 100 0 0 0")
        self.assertIsNone(self.sampler.cpu_load())
        self.put("proc/stat", "cpu 160 0 115 720 105 0 0 0")
        self.assertAlmostEqual(self.sampler.cpu_load(), 75)
        self.assertAlmostEqual(self.sampler.cpu_load(), 75)  # same tick
        self.put("proc/meminfo", "MemTotal: 16777216 kB\nMemFree: 1 kB\nMemAvailable: 4194304 kB")
        self.put("sys/class/hwmon/hwmon0/name", "nvme")
        self.put("sys/class/hwmon/hwmon0/temp1_input", 99000)
        self.put("sys/class/hwmon/hwmon1/name", "coretemp")
        self.put("sys/class/hwmon/hwmon1/temp1_input", 61000)
        self.put("sys/class/hwmon/hwmon1/temp1_label", "Package id 0")
        self.put("sys/class/hwmon/hwmon1/temp2_input", 70000)
        self.put("sys/class/hwmon/hwmon1/temp2_label", "Core 0")
        self.put("sys/devices/system/cpu/cpu0/cpufreq/scaling_cur_freq", 1000000)
        self.put("sys/devices/system/cpu/cpu1/cpufreq/scaling_cur_freq", 3000000)
        values = self.sampler.sample(("memory.used", "memory.free", "cpu.temp", "cpu.freq", "time.hour"))
        self.assertEqual(values, {"memory.used": 75, "memory.free": 4, "cpu.temp": 61,
                                  "cpu.freq": 2000, "time.hour": 3.5})

    def test_battery_ignores_peripherals(self):
        base = "sys/class/power_supply/"
        for name, value in (("type", "Battery"), ("scope", "Device"), ("capacity", 5)):
            self.put(base + "A-mouse/" + name, value)
        for name, value in (("type", "Battery"), ("capacity", 81), ("status", "Discharging"),
                            ("energy_now", 40), ("power_now", 10)):
            self.put(base + "BAT0/" + name, value)
        names = ("battery.charge", "battery.time", "battery.charging")
        self.assertEqual(list(self.sampler.sample(names).values()), [81, 4, 0])
        self.put(base + "BAT0/status", "Charging")
        self.assertEqual(list(self.sampler.sample(names).values()), [81, None, 1])

    def test_network_uses_default_route_and_real_elapsed_time(self):
        head = "Iface Destination Gateway Flags RefCnt Use Metric Mask"
        self.put("proc/net/route", head + "\neth0 00000000 1 0003 0 0 100 00000000\nwlan0 00000000 1 0003 0 0 600 00000000")
        for name, value in (("rx_bytes", 0), ("tx_bytes", 0)):
            self.put("sys/class/net/eth0/statistics/" + name, value)
        self.sampler.prime()
        self.now = 2
        self.put("sys/class/net/eth0/statistics/rx_bytes", 20480)
        self.put("sys/class/net/eth0/statistics/tx_bytes", 2048)
        self.assertEqual(self.sampler.sample(("net.down", "net.up")), {"net.down": 10, "net.up": 1})
        self.put("proc/net/wireless", "a\nb\nwlan0: 0000 35. -60. -256 0 0 0 0 0 0")
        self.assertEqual(self.sampler.wifi_signal(), 50)

    def test_amd_graphics(self):
        base = "sys/class/drm/card1/device/"
        for name, value in (("gpu_busy_percent", 33), ("hwmon/hwmon4/temp1_input", 48000),
                            ("mem_info_vram_used", 2), ("mem_info_vram_total", 8)):
            self.put(base + name, value)
        self.assertEqual(self.sampler.sample(("gpu.load", "gpu.temp", "gpu.memory")),
                         {"gpu.load": 33, "gpu.temp": 48, "gpu.memory": 25})


    def test_elements_of_the_processor_and_of_the_disks(self):
        def cores(first, second):
            self.put("proc/stat", f"cpu 0 0 0 0 0 0 0 0\ncpu0 {first} 0 0 100 0 0 0 0\n"
                                  f"cpu1 {second} 0 0 100 0 0 0 0\nintr 5")

        def disks(sda, nvme):
            self.put("proc/diskstats", "\n".join(
                f"8 0 {name} 1 0 {done[0]} 0 1 0 {done[1]} 0 0 {done[2]} 0"
                for name, done in (("sda", sda), ("nvme0n1", nvme), ("sda1", sda), ("loop0", (9, 9, 9)))))

        for name in ("sda", "nvme0n1"):
            self.put(f"sys/block/{name}/device/model", name)
        self.put("sys/block/loop0/size", 0)
        cores(0, 0)
        disks((0, 0, 0), (0, 0, 0))
        names = ("cpu.load:0", "cpu.load:1", "cpu.load:7", "disk.read", "disk.write:sda", "disk.busy",
                 "disk.busy:sda", "disk.read:../sda", "disk.read:sda1")
        self.assertEqual(set(self.sampler.sample(names).values()), {None})
        self.now = 2
        cores(100, 0)
        self.put("proc/stat", "cpu 0 0 0 0\ncpu0 100 0 0 200 0 0 0 0\ncpu1 0 0 0 200 0 0 0 0")
        disks((4096, 8192, 500), (4096, 0, 1000))
        self.assertEqual(self.sampler.sample(names), {
            "cpu.load:0": 50, "cpu.load:1": 0, "cpu.load:7": None, "disk.read": 2, "disk.write:sda": 2,
            "disk.busy": 50, "disk.busy:sda": 25, "disk.read:../sda": None, "disk.read:sda1": None})
        self.assertEqual(self.sampler.items("cpu.load"), ["0", "1"])
        self.assertEqual(self.sampler.items("disk.read"), ["nvme0n1", "sda"])
        self.assertEqual(self.sampler.items("memory.used"), [])
        self.assertEqual(self.sampler.top("cpu.average"), 2)

    def test_mounted_folders_leave_out_shares_and_images(self):
        for folder in ("home", "media/Mes photos", "snap/x", "nas"):
            (self.root / folder).mkdir(parents=True)
        self.put("proc/self/mounts", "/dev/sda2 / ext4 rw 0 0\n/dev/sda3 /home ext4 rw 0 0\n"
                 "/dev/sdb1 /media/Mes\\040photos vfat rw 0 0\n/dev/loop1 /snap/x squashfs ro 0 0\n"
                 "nas:/data /nas nfs rw 0 0\n/dev/sda3 /srv ext4 rw 0 0\ntmpfs /run tmpfs rw 0 0")
        self.assertEqual(self.sampler.items("disk.used"), ["/", "/home", "/media/Mes photos"])
        values = self.sampler.sample(("disk.used:/home", "disk.free:/media/Mes photos", "disk.used:/nas",
                                      "disk.used:/../..", "disk.used:/etc"))
        self.assertEqual([value is None for value in values.values()], [False, False, True, True, True])

    def test_sensors_keep_their_name_when_folders_are_renumbered(self):
        def machine(order):
            for number, (name, files) in zip(order, (
                    ("nct6775", {"fan1_input": 900, "fan2_input": 1400, "fan2_label": "Boîtier", "in0_input": 1048}),
                    ("nvme", {"temp1_input": 41000, "temp1_label": "Composite"}),
                    ("acpitz", {"temp1_input": 255000}))):
                for file, value in {"name": name, **files}.items():
                    self.put(f"{base}/hwmon{number}/{file}", value)

        names = ("sensor.temp", "sensor.temp:nvme/Composite", "sensor.fan", "sensor.fan:nct6775/fan1",
                 "sensor.fan:nct6775/Boîtier", "sensor.volt", "sensor.fan:nct6775/fan9")
        for base, order in (("sys/class/hwmon", (0, 1, 2)), ("other/sys/class/hwmon", (2, 0, 1))):
            machine(order)
            sampler = metrics.Sampler(self.root / base.removesuffix("sys/class/hwmon"))
            self.assertEqual(list(sampler.sample(names).values()), [41, 41, 1400, 900, 1400, 1.048, None])
            self.assertEqual(sampler.items("sensor.fan"), ["nct6775/fan1", "nct6775/Boîtier"])
        self.assertEqual(list(metrics.numbered([("nvme/A", 1), ("nvme/A", 2)])), ["nvme/A", "nvme/A #2"])

    def test_memory_pressure_battery_and_text(self):
        self.put("proc/meminfo", "MemTotal: 8388608 kB\nBuffers: 1048576 kB\nCached: 2097152 kB\nShmem: 1048576 kB\n"
                                 "SReclaimable: 0 kB\nSwapTotal: 100 kB\nSwapFree: 75 kB")
        self.put("proc/pressure/memory", "some avg10=12.50 avg60=0.00 avg300=0.00 total=1\nfull avg10=9.00 total=1")
        self.put("proc/loadavg", "1.25 0.5 0.4 2/900 77")
        base = "sys/class/power_supply/BAT0/"
        for name, value in (("type", "Battery"), ("current_now", 2000000), ("voltage_now", 11000000)):
            self.put(base + name, value)
        self.put("etc/os-release", 'NAME=x\nPRETTY_NAME="Debian GNU/Linux 13 (trixie)"')
        self.put("proc/sys/kernel/hostname", "atelier")
        self.put("proc/net/route", "h\neth0 00000000 1 0003 0 0 100 00000000")
        self.put("sys/class/net/eth0/statistics/rx_bytes", 3 << 30)
        self.put("sys/class/net/lo/statistics/rx_bytes", 1)
        with patch.object(metrics.Sampler, "address", staticmethod(lambda name: "10.0.0.2 " + name)):
            values = self.sampler.sample(("memory.cache", "memory.swap", "memory.pressure", "cpu.average",
                                          "battery.power", "system.name", "system.host", "net.address", "net.public",
                                          "net.received", "net.address:../eth0", "system.failed"))
        self.assertEqual(list(values.values()), [2, 25, 12.5, 1.25, 22, "Debian GNU/Linux 13 (trixie)", "atelier",
                                                 "10.0.0.2 eth0", None, 3, None, None])
        self.assertEqual(self.sampler.items("net.down"), ["eth0"])
        self.assertEqual(self.sampler.top("memory.free"), 8)

    def test_available_updates_are_counted_once_per_change(self):
        """apt runs in the background, only after its files changed and at most once a minute."""
        answer = ("NOTE: This is only a simulation!\nInst libc6 [2.41-12] (2.41-12+deb13u1 Debian:13.2/stable [amd64])\n"
                  "Inst linux-image-6.12.90 (6.12.90-1 Debian:13.2/stable [amd64])\n"
                  "Inst bash [5.2.37-2] (5.2.37-3 Debian:13.2/stable [amd64]) []\nConf bash (5.2.37-3 Debian:13.2/stable [amd64])\n")
        read = self.sampler.system_updates
        with patch.object(metrics.Updates, "ask", side_effect=[answer, "", OSError("apt")]) as ask:
            with self.assertRaises(OSError):  # a system without apt
                read()
            (self.root / "var/lib/apt/lists").mkdir(parents=True)

            def install(package):
                self.put("var/lib/dpkg/status", package)
                stamp = 1_700_000_000 + len(package)
                os.utime(self.root / "var/lib/dpkg/status", (stamp, stamp))

            def settled():
                read()
                self.sampler.updates.thread.join()
                return read()

            install("a")
            self.assertEqual([settled(), read(), ask.call_count], [2, 2, 1])  # a new package is not an update
            install("ab")
            self.assertEqual([settled(), ask.call_count], [2, 1])  # the known number stays until the next count
            self.now += metrics.Updates.PAUSE
            self.assertEqual([settled(), ask.call_count], [0, 2])
            self.now += 10 * metrics.Updates.PAUSE
            self.assertEqual([settled(), ask.call_count], [0, 2])
            install("abc")
            self.assertEqual([settled(), ask.call_count], [None, 3])  # a failure hides a number that may be wrong

    def test_programs_group_their_processes(self):
        def process(pid, name, ticks, pages, start=50):
            fields = ["S", *["0"] * 10, str(ticks), "0", *["0"] * 5, "0", str(start), "0"]
            fields[11], fields[12], fields[19] = str(ticks), "0", str(start)
            self.put(f"proc/{pid}/stat", f"{pid} ({name}) " + " ".join(fields))
            self.put(f"proc/{pid}/statm", f"0 {pages + 5} 5 0 0 0 0")
            self.put(f"proc/{pid}/comm", name)

        gib = (1 << 30) // 4096
        self.put("proc/stat", "cpu 0 0 0 1000 0 0 0 0")
        process(1, "web (1) x", 100, gib)
        process(2, "web (1) x", 100, gib)
        process(3, "edit", 100, gib, start=60)
        names = ("process.cpu", "process.cpu:2", "process.memory", "process.count", "process.cpu:9")
        with patch.object(language, "current", "en"), patch("os.sysconf", return_value=4096):
            self.assertEqual(list(self.sampler.sample(names).values()), [None, None, "web (1) x · 2.0 GiB", 3, None])
            self.put("proc/stat", "cpu 0 0 0 2000 0 0 0 0")
            process(1, "web (1) x", 200, gib)
            process(2, "web (1) x", 300, gib)
            process(3, "edit", 40, gib, start=1500)  # the number was given to a new process
            self.assertEqual(list(self.sampler.sample(names[:2]).values()), ["web (1) x · 30 %", "edit · 4 %"])

    def test_intel_and_second_card(self):
        self.put("sys/class/drm/card0/gt/gt0/rc6_residency_ms", 1000)
        self.put("sys/class/drm/card0/gt/gt0/rps_act_freq_mhz", 900)
        self.put("sys/class/drm/card0-DP-1/status", "connected")
        self.put("sys/class/drm/card1/device/gpu_busy_percent", 33)
        self.put("sys/class/drm/card1/device/hwmon/hwmon4/power1_average", 25000000)
        names = ("gpu.active", "gpu.freq", "gpu.load", "gpu.load:card0", "gpu.power", "gpu.temp")
        self.assertIsNone(self.sampler.sample(names)["gpu.active"])
        self.now = 2
        self.put("sys/class/drm/card0/gt/gt0/rc6_residency_ms", 2500)
        self.assertEqual(list(self.sampler.sample(names).values()), [25, 900, 33, None, 25, None])
        self.assertEqual(self.sampler.items("gpu.load"), ["card0", "card1"])

    def test_recent_intel_card(self):
        """xe numbers the chip 2, gives no power and counts the use of each program in cycles."""
        self.put("sys/devices/0000:03:00.0/hwmon/hwmon5/name", "xe")
        for name, value in (("temp2_input", 54000), ("temp3_input", 60000), ("fan1_input", 1350), ("energy1_input", 5e6)):
            self.put("sys/devices/0000:03:00.0/hwmon/hwmon5/" + name, value)
        (self.root / "sys/class/drm/card0").mkdir(parents=True)
        (self.root / "sys/class/drm/card0/device").symlink_to(self.root / "sys/devices/0000:03:00.0")
        for program in (10, 11):
            for name in (3, 4):  # both lead to the same counters
                (self.root / f"proc/{program}/fd").mkdir(parents=True, exist_ok=True)
                (self.root / f"proc/{program}/fd/{name}").symlink_to("/dev/dri/renderD128")

        def counters(program, render, copy, total):
            for name in (3, 4):
                self.put(f"proc/{program}/fdinfo/{name}",
                         f"drm-driver:\txe\ndrm-client-id:\t{program}\ndrm-pdev:\t0000:03:00.0\n"
                         f"drm-cycles-rcs:\t{render}\ndrm-total-cycles-rcs:\t{total}\n"
                         f"drm-cycles-bcs:\t{copy}\ndrm-total-cycles-bcs:\t{total}\ndrm-engine-capacity-bcs:\t2")
        counters(10, 100, 0, 1000)
        counters(11, 500, 0, 1000)
        names = ("gpu.temp", "gpu.fan", "gpu.power", "gpu.load")
        self.assertTrue(self.sampler.available("gpu.load") and self.sampler.available("gpu.power"))
        self.now = 2
        counters(10, 350, 800, 2000)
        counters(11, 600, 0, 2000)
        self.put("sys/devices/0000:03:00.0/hwmon/hwmon5/energy1_input", 65e6)
        self.assertEqual(list(self.sampler.sample(names).values()), [54, 1350, 30, 40])
        self.put("sys/devices/0000:03:00.0/power/runtime_status", "suspended")
        self.assertEqual(set(self.sampler.sample(names).values()), {None})

    def test_integrated_intel_card(self):
        """i915 gives the time of each engine. A program that starts between two readings does not count at once."""
        (self.root / "sys/devices/0000:00:02.0").mkdir(parents=True)
        (self.root / "sys/class/drm/card0").mkdir(parents=True)
        (self.root / "sys/class/drm/card0/device").symlink_to(self.root / "sys/devices/0000:00:02.0")
        for program in (10, 11):
            (self.root / f"proc/{program}/fd").mkdir(parents=True)
            (self.root / f"proc/{program}/fd/3").symlink_to("/dev/dri/card0")
        text = "drm-client-id: {0}\ndrm-pdev: 0000:00:02.0\ndrm-engine-render: {1} ns\ndrm-engine-capacity-video: 2"
        self.put("proc/10/fdinfo/3", text.format(10, 10 ** 12))
        self.assertIsNone(self.sampler.sample(["gpu.load"])["gpu.load"])
        self.now = 2
        self.put("proc/10/fdinfo/3", text.format(10, 10 ** 12 + 5 * 10 ** 8))
        self.put("proc/11/fdinfo/3", text.format(11, 10 ** 12))
        self.assertEqual(self.sampler.sample(["gpu.load"])["gpu.load"], 25)
        self.assertFalse(self.sampler.available("gpu.power") or self.sampler.available("gpu.temp"))
        for program in (10, 11):  # a driver without counters, such as the one of a virtual machine
            self.put(f"proc/{program}/fdinfo/3", "pos: 0\nflags: 02100002")
        self.assertFalse(metrics.Sampler(self.root).available("gpu.load"))

    def test_processor_power(self):
        folder = "sys/class/powercap/intel-rapl:"
        self.assertFalse(self.sampler.available("cpu.power"))
        for zone, name, energy in (("0", "package-0", 90e6), ("0:0", "core", 5e6), ("1", "psys", 7e6)):
            self.put(folder + zone + "/name", name)
            self.put(folder + zone + "/energy_uj", energy)
            self.put(folder + zone + "/max_energy_range_uj", 100e6)
        self.assertTrue(self.sampler.available("cpu.power"))
        self.now = 2
        self.put(folder + "0/energy_uj", 14e6)  # the counter has started again
        self.assertEqual(self.sampler.sample(["cpu.power"])["cpu.power"], 12)

    def test_sensors_have_plain_names(self):
        for item, title in (("k10temp/Tdie", "AMD processor · chip"), ("coretemp/Package id 0", "Intel processor · whole processor"),
                            ("coretemp/Core 4", "Intel processor · core 4"), ("amdgpu/junction", "AMD graphics · hottest point"),
                            ("nvme #2/Composite", "SSD #2 · whole disk"), ("iwlwifi_1/temp1", "Wi-Fi · sensor 1"),
                            ("nct6798/fan2", "nct6798 · fan 2"), ("coretemp/Package id 1", "Intel processor · whole processor 1")):
            self.assertEqual(metrics.item_label("sensor.temp:" + item), title)
        for item, title in (("i915", "Intel · i915"), ("amdgpu #2", "AMD · amdgpu #2"), ("card0", "card0")):
            self.assertEqual(metrics.item_label("gpu.load:" + item), title)

    def test_every_reason_belongs_to_a_measurement(self):
        self.assertLessEqual(drivers.REASONS.keys(), {*metrics.METRICS, *metrics.TEXTS})
        self.assertIn("own", drivers.reason("gpu.temp:i915"))
        self.assertIn("This computer", drivers.reason("disk.used:/nowhere"))

    def test_nvidia_library(self):
        """A small library with the functions of NVIDIA. No card is needed."""
        code = """
        int nvmlInit_v2(void) { return 0; }
        int nvmlDeviceGetHandleByIndex_v2(unsigned i, void **h) { *h = (void *)0x1234567890; return i; }
        static int ok(void *h) { return h == (void *)0x1234567890 ? 0 : 2; }
        int nvmlDeviceGetUtilizationRates(void *h, unsigned *u) { u[0] = 37; u[1] = 9; return ok(h); }
        int nvmlDeviceGetMemoryInfo(void *h, unsigned long long *m) { m[0] = 8; m[1] = 6; m[2] = 2; return ok(h); }
        int nvmlDeviceGetPowerUsage(void *h, unsigned *v) { *v = 45500; return ok(h); }
        int nvmlDeviceGetTemperature(void *h, unsigned s, unsigned *v) { *v = 61; return ok(h) + s; }
        int nvmlDeviceGetTemperatureV(void *h, unsigned *v) { v[2] = 63; return v[0] == (12 | 1 << 24) ? ok(h) : 25; }
        int nvmlDeviceGetFanSpeedRPM(void *h, unsigned *v) { v[2] = 1500; return v[0] == (12 | 1 << 24) ? ok(h) : 25; }
        int nvmlDeviceGetClockInfo(void *h, unsigned s, unsigned *v) { return 3; }
        """
        if not shutil.which("gcc"):
            library = FakeNvml()
        else:
            source, target = self.root / "nvml.c", self.root / "nvml.so"
            source.write_text(code)
            subprocess.run(["gcc", "-shared", "-fPIC", "-o", str(target), str(source)], check=True)
            library = ctypes.CDLL(str(target))
        state = self.root / "gpus/0000:01:00.0/power/runtime_status"
        self.put("gpus/0000:01:00.0/power/runtime_status", "active")
        with patch.multiple(nvidia, _library=None, _handles={}, DEVICES=self.root / "gpus", CARDS=self.root / "cards"), \
                patch("ctypes.CDLL", return_value=library) as opened:
            self.assertEqual([nvidia.read(key) for key in ("load", "memory", "power", "temp", "")],
                             [37, 25, 45.5, 61, None])
            self.assertEqual(nvidia.read("fan"), 1500)
            with patch.object(nvidia, "ask", side_effect=self.newer(nvidia.ask)):
                self.assertEqual(nvidia.read("temp"), 63)
            with self.assertRaises(ValueError):
                nvidia.read("freq")
            opened.assert_called_once()
            state.write_text("suspended\n")
            self.assertIsNone(nvidia.read("load"))
            self.assertEqual(nvidia.count(), 1)
            self.put("cards/0000:01:00.0/information", "")
            self.put("cards/0000:02:00.0/information", "")
            self.assertEqual(nvidia.count(), 2)
            self.assertRaises(ValueError, nvidia.read, "temp", 1)  # this library only has one card

    @staticmethod
    def newer(ask):
        """A driver without the former function for the temperature."""
        def call(function, *args):
            if function == "nvmlDeviceGetTemperature":
                raise ValueError(function)
            return ask(function, *args)
        return call

    def test_only_requested_files_are_read_and_only_once(self):
        self.put("proc/stat", "cpu 1 0 0 1 0 0 0 0\ncpu0 1 0 0 1 0 0 0 0\ncpu1 1 0 0 1 0 0 0 0")
        self.put("proc/meminfo", "MemTotal: 4 kB\nMemAvailable: 1 kB")
        opened, original = [], Path.open

        def spy(path, *args, **kwargs):
            opened.append(str(path.relative_to(self.root)))
            return original(path, *args, **kwargs)

        with patch.object(Path, "open", spy):
            self.sampler.sample(("cpu.load", "cpu.load:0", "cpu.load:1"))
            self.assertEqual(opened, ["proc/stat"])
            opened.clear()
            self.sampler.sample(("time.hour",))
            self.assertEqual(opened, [])


class FakeNvml:
    """The same answers without a compiler."""

    def __getattr__(self, name):
        def call(*args):
            if name == "nvmlDeviceGetClockInfo":
                return 3
            target = args[-1]._obj if args else None
            if name == "nvmlDeviceGetUtilizationRates":
                target.gpu = 37
            elif name == "nvmlDeviceGetMemoryInfo":
                target.total, target.used = 8, 2
            elif name == "nvmlDeviceGetTemperatureV":
                target.degrees = 63
            elif name == "nvmlDeviceGetFanSpeedRPM":
                target.speed = 1500
            elif name == "nvmlDeviceGetHandleByIndex_v2" and args[0].value:
                return 2
            elif target is not None:
                target.value = {"nvmlDeviceGetPowerUsage": 45500, "nvmlDeviceGetTemperature": 61}.get(name, 1)
            return 0
        return call


class ProjectTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.work = Path(folder.name)
        self.assets = store.Assets(self.work)
        self.project = portable.Project.create(META, store.DEFAULT_CAMERA, "test",
                                               QImage(8, 8, QImage.Format.Format_RGB32))

    def members(self, path):
        with zipfile.ZipFile(path) as archive:
            return {name: archive.read(name) for name in archive.namelist()}

    def test_round_trip_and_minimum_version(self):
        data, uid = scene()
        still, moving = self.work / "still.atelier", self.work / "moving.atelier"
        store.write(still, data, self.assets, self.project)
        data["animations"].append(motion.animation("Orbit", uid))
        data["bindings"].append(motion.binding("memory.used", uid, "scale"))
        store.write(moving, data, self.assets, self.project)
        for path, version, count in ((still, "1.2.8", 0), (moving, "1.2.9", 1)):
            files = self.members(path)
            self.assertEqual(json.loads(files["theme.json"])["minAtelier"], version)
            self.assertEqual(len(json.loads(files["bindings.json"])), count)
            # scene.json keeps the exact 1.2.8 layout.
            self.assertFalse(json.loads(files["scene.json"]).keys() & set(store.MOTION))
        self.assertEqual(store.load(moving, store.Assets(self.work))[0], data)

    def test_new_measurements_ask_for_this_version(self):
        for kind, source, prop, version in (("Cube", "cpu.load", "scale", "1.2.9"), ("Cube", "cpu.load:2", "scale", "1.3.1"),
                                            ("Cube", "disk.read", "scale", "1.3.1"), ("Text", "system.host", "text", "1.3.1"),
                                            ("Cube", "system.updates", "scale", "1.5.2")):
            data, uid = scene(kind)
            data["bindings"].append(motion.binding(source, uid, prop))
            path = self.work / "links.atelier"
            store.write(path, data, self.assets, self.project, overwrite=True)
            with self.subTest(source):
                self.assertEqual(json.loads(self.members(path)["theme.json"])["minAtelier"], version)
                self.assertEqual(store.load(path, store.Assets(self.work))[0], data)

    def test_tampered_links_are_refused(self):
        data, uid = scene()
        data["bindings"].append(motion.binding("cpu.load", uid, "scale"))
        path = self.work / "ok.atelier"
        store.write(path, data, self.assets, self.project)
        files = self.members(path)
        link = json.loads(files["bindings.json"])
        link[0]["source"] = "sh -c id"
        info = json.loads(files["theme.json"])
        for raw in (json.dumps(link).encode(), b"{}", b"[1]"):
            info["sha256"]["bindings.json"] = store.digest(raw)
            bad = self.work / "bad.atelier"
            with zipfile.ZipFile(bad, "w") as archive:
                for name, content in {**files, "bindings.json": raw,
                                      "theme.json": json.dumps(info).encode()}.items():
                    archive.writestr(name, content)
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                store.load(bad, store.Assets(self.work))

    def test_delete_duplicate_and_undo_keep_links_consistent(self):
        doc = Document(store.empty(), self.assets)
        doc.add(store.item("Cube"))
        before = doc.snapshot()
        uid = doc.items[0]["id"]
        doc.data["animations"].append(motion.animation("Spin", uid))
        doc.data["bindings"].append(motion.binding("cpu.load", uid, "scale"))
        doc.commit(before)
        doc.action("duplicate")
        copy = doc.items[1]["id"]
        for key in store.MOTION:
            self.assertEqual([e["target"] for e in doc.data[key]], [uid, copy])
        doc.select([0])
        doc.action("delete")
        for key in store.MOTION:
            self.assertEqual([e["target"] for e in doc.data[key]], [copy])
        doc.history()
        self.assertEqual(len(doc.data["bindings"]), 2)


class StudioMotionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.work = Path(folder.name)
        self.load = 50
        test = self

        def sample(_, names):
            return {name: test.load if name == "cpu.load" else None for name in names}

        patcher = patch("metrics.Sampler.sample", sample)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.editor = Studio(demo=False)
        self.errors = []
        self.editor.message = self.errors.append
        self.editor.show()
        self.addCleanup(self.close_editor)
        QTest.qWait(45)

    def close_editor(self):
        self.editor.saved = deepcopy(self.editor.doc.data)
        self.editor.close()
        self.editor.deleteLater()
        QApplication.processEvents()

    def wait(self, test):
        deadline = time.monotonic() + 7
        while not test() and time.monotonic() < deadline:
            QTest.qWait(20)
        self.assertTrue(test(), self.errors)

    @staticmethod
    def pick(section, name):
        if section.key == "animations":
            next(a for a in section.menu.actions() if a.text() == name).trigger()
            return
        source = next(s for s in [*metrics.METRICS, *metrics.TEXTS] if metrics.label(s) == name)
        with patch("motion_panel.choose", return_value=source):
            section.add.click()

    def test_link_from_menus_survives_rename_and_reopen(self):
        v = self.editor
        v.add("Cube")
        self.pick(v.bindings, "Processor load")
        prop = v.bindings.fields["property"]
        self.assertEqual(prop.currentData(), "spin z")
        self.assertEqual(v.canvas.mode, "playing")
        link = v.doc.data["bindings"][0]
        self.assertEqual((link["out_low"], link["out_high"]), (10, 120))
        self.wait(lambda: v.canvas.readings.get(link["id"]) == 50)
        self.assertEqual(v.bindings.reading.text(), "50.0 %")
        self.wait(lambda: v.canvas.frames and v.canvas.frames[0].get("rz", 0) > 5)
        v.change("name", "Ventilateur")
        path = self.work / "fan.atelier"
        v.save_to(path)
        saved = deepcopy(v.doc.data)
        v.new(False)
        self.assertEqual(v.canvas.mode, "stopped")
        v.open_path(path)
        self.assertEqual(v.doc.data, saved)
        self.assertEqual(v.doc.items[0]["name"], "Ventilateur")
        self.assertEqual(v.canvas.frames, [])
        v.playback.click()
        self.wait(lambda: v.canvas.frames and v.canvas.frames[0].get("rz", 0) > 5)
        self.assertFalse(self.errors)

    def test_list_searches_opens_elements_and_measures_what_it_shows(self):
        asked = []

        def sample(_, names):
            asked.append(set(names))
            return {name: 12.34 if name.startswith("cpu.load") else None for name in names}

        items = lambda _, source: {"cpu.load": ["0", "1"], "disk.used": ["/", "/home"]}.get(source, [])
        with patch("metrics.Sampler.sample", sample), patch("metrics.Sampler.items", items):
            picker = MetricPicker(self.editor, "disk.used:/ailleurs")
            self.addCleanup(picker.deleteLater)
            picker.show()
            self.assertEqual(picker.source, "disk.used:/ailleurs")  # from another computer
            self.assertNotIn("system.host", picker.rows)
            row = picker.rows["cpu.load"]
            self.wait(lambda: row.text(1) == "12.3 %")
            self.assertEqual(picker.rows["memory.used"].text(1), "Unavailable")
            self.assertEqual(picker.rows["cpu.load:1"].text(1), "…")
            picker.search.setText("processor cpu 1")
            self.wait(lambda: picker.rows["cpu.load:1"].text(1) == "12.3 %")
            self.wait(lambda: asked[-1] == {"cpu.load", "cpu.load:1"})
            self.assertEqual(picker.source, "cpu.load:1")  # the first match is ready
            picker.search.setText("zzz")
            self.assertFalse(picker.ok.isEnabled())
            picker.search.setText("PROCESSOR Cpu 1")
            picker.ok.click()
            self.assertEqual((picker.result(), picker.source), (1, "cpu.load:1"))
            self.assertFalse(picker.reader.isRunning() or picker.timer.isActive())
            empty = MetricPicker(self.editor, text=True)
            self.addCleanup(empty.deleteLater)
            self.assertFalse(empty.ok.isEnabled())
            self.assertIn("system.host", empty.rows)
            empty.reject()

    def test_gauge_shows_the_unit_of_its_measurement(self):
        v = self.editor
        v.add("Gauge")
        self.pick(v.bindings, "Temperature sensor")
        self.assertEqual(v.doc.items[0]["text"], " °C")
        with patch("motion_panel.choose", return_value="memory.used"):
            v.bindings.fields["source"].click()
        self.assertEqual(v.doc.items[0]["text"], "%")
        v.change("text", " degrés")
        with patch("motion_panel.choose", return_value="sensor.fan"):
            v.bindings.fields["source"].click()
        self.assertEqual(v.doc.items[0]["text"], " degrés")
        v.undo.click()
        v.undo.click()
        v.undo.click()
        self.assertEqual((v.doc.items[0]["text"], v.doc.data["bindings"][0]["source"]), (" °C", "sensor.temp"))

    def test_text_follows_the_computer_and_changes_with_its_source(self):
        v = self.editor
        names = {"process.cpu": "blender · 40 %", "cpu.load": 50}
        with patch("metrics.Sampler.sample", lambda _, asked: {name: names.get(name) for name in asked}):
            v.add("Text")
            before = v.canvas.picture()
            self.pick(v.bindings, "Busiest program")
            link = v.doc.data["bindings"][0]
            self.assertEqual((link["property"], link["fallback"]), ("text", None))
            self.assertFalse(v.bindings.form.isRowVisible(v.bindings.fields["in_low"]))
            self.wait(lambda: v.canvas.frames == [{"text": "blender · 40 %"}])
            self.assertEqual(v.canvas.items[0].property("columns"), "blender · 40 %")
            self.assertEqual(v.bindings.reading.text(), "blender · 40 %")
            v.simulate.setChecked(True)  # a slider cannot replace a name
            self.wait(lambda: v.canvas.frames == [{"text": "blender · 40 %"}])
            v.simulate.setChecked(False)
            self.assertGreater(gap(v.canvas.grabFramebuffer(), before), 100)
            self.assertLess(gap(v.canvas.picture(), before), 8)  # a saved image shows no private name
            with patch("motion_panel.choose", return_value="cpu.load"):
                v.bindings.fields["source"].click()
            link = v.doc.data["bindings"][0]
            self.assertEqual((link["source"], link["property"], link["in_high"]), ("cpu.load", "spin z", 100))
            with patch("motion_panel.choose", return_value="net.address"):
                v.bindings.fields["source"].click()
            self.wait(lambda: v.canvas.frames == [{"missing": True}])
            with patch("motion_panel.choose", return_value=None):
                v.bindings.fields["source"].click()
            self.assertEqual(v.doc.data["bindings"][0]["source"], "net.address")
        self.assertFalse(self.errors)

    def test_play_pause_stop_and_simulation_change_the_picture(self):
        v = self.editor
        v.add("Cube", sx=1.4)
        v.canvas.panel.setProperty("clean", True)
        QTest.qWait(80)
        rest = v.canvas.grabFramebuffer()
        self.pick(v.bindings, "Processor load")
        v.bindings.set("property", "turn z")
        v.bindings.fields["out_high"].setValue(45)
        v.bindings.fields["smooth"].setValue(0)
        v.simulate.setChecked(True)
        v.level.setValue(100)
        self.wait(lambda: v.canvas.frames[0].get("rz") == 45)
        QTest.qWait(60)
        self.assertNotEqual(v.canvas.grabFramebuffer(), rest)
        v.playback.click()
        self.assertEqual(v.canvas.mode, "paused")
        self.assertFalse(v.canvas.animation.isActive())
        self.assertEqual(v.canvas.frames[0]["rz"], 45)
        # Saving uses the edited pose, then restores the paused frame.
        v.canvas.picture()
        self.assertEqual(v.canvas.frames[0]["rz"], 45)
        v.stop.click()
        self.assertEqual(v.canvas.frames, [])
        QTest.qWait(80)
        self.assertEqual(v.canvas.grabFramebuffer(), rest)

    def test_tutorial_steps_build_the_shipped_example(self):
        """Follow docs/tutoriel-ventilateur.md with the controls it names."""
        self.close_editor()
        self.enterContext(patch.object(language, "current", "fr"))
        self.editor = v = Studio(demo=False)
        v.message = self.errors.append
        v.show()

        def click(text, choice=None):
            def choose():
                """Search the list, then press its button."""
                picker = QApplication.activeModalWidget()
                picker.search.setText(choice)
                row = next(r for s, r in picker.rows.items() if r.text(0) == choice and not r.isHidden())
                picker.tree.setCurrentItem(row)
                picker.ok.click()
            if choice:
                QTimer.singleShot(50, choose)
            next(b for b in v.findChildren(QPushButton) if b.text() == text).click()

        def menu(text, entry):
            button = next(b for b in v.findChildren(QPushButton) if b.text() == text)
            next(a for a in button.menu().actions() if a.text() == entry).trigger()

        def fill(**values):
            for key, value in values.items():
                v.spins[key].setValue(value)

        menu("Fichier", "Nouvelle scène")
        model = str(store.EXAMPLES / "Ventilateur.glb")
        with patch("visual_editor.QFileDialog.getOpenFileName", return_value=(model, "")):
            click("Importer GLB / glTF…")
        fill(sx=0.8, sy=0.8, sz=0.8)
        click("+ Liaison", choice="Charge du processeur")
        self.assertEqual(v.bindings.fields["property"].currentText(), "Vitesse de rotation Z")
        menu("+ Widget", "Jauge")
        fill(sx=0.6, sy=0.6)
        with patch("visual_editor.QColorDialog.getColor", return_value=QColor("#ffc666")):
            v.color.click()
        click("+ Liaison", choice="Charge du processeur")
        self.assertEqual(v.bindings.fields["property"].currentText(), "Valeur")
        click("Anneau")
        fill(sx=1.45, sy=1.45, sz=0.3)
        v.finish.setCurrentIndex(v.finish.findText("Néon"))
        v.finish.activated.emit(v.finish.currentIndex())
        menu("+ Animation", "Respiration lumineuse")
        menu("+ Widget", "Texte")
        v.text.setText("Processeur")
        v.text.editingFinished.emit()
        fill(y=80)
        menu("+ Widget", "Horloge")
        fill(y=-80)
        v.simulate.setChecked(True)
        v.level.setValue(100)
        self.wait(lambda: v.canvas.frames[1].get("value") == 100)

        def content(scene):
            """The scene with positions in place of the random identifiers."""
            text = json.dumps(scene, sort_keys=True)
            entries = scene["objects"] + scene["animations"] + scene["bindings"]
            for i, entry in enumerate(entries):
                text = text.replace(entry["id"], str(i))
            return json.loads(text)

        built = content(v.doc.data)
        v.saved = deepcopy(v.doc.data)
        menu("Fichier", "Exemple Ventilateur")
        self.assertEqual(content(v.doc.data), built)
        self.assertFalse(self.errors)
        self.wait(v.canvas.panel.modelsReady)
        path = self.work / "exemple.atelier"
        v.save_to(path)
        saved = deepcopy(v.doc.data)
        v.new(False)
        v.open_path(path)
        self.assertEqual(v.doc.data, saved)
        # An unreadable example leaves the current scene in place.
        with patch.object(store, "EXAMPLES", self.work):
            menu("Fichier", "Exemple Ventilateur")
        self.assertEqual(len(self.errors), 1)
        self.assertEqual(v.doc.data, saved)

    def still_canvas(self):
        """Three objects at rest. Frames are given by hand, no timer runs."""
        v = self.editor
        for kind in ("Cube", "Sphere", "Counter"):
            v.add(kind)
        for timer in (v.canvas.animation, v.canvas.sampling, v.canvas.clock):
            timer.stop()
        v.canvas.show_frames([{}, {}, {}])
        return v.canvas

    def test_a_frame_writes_only_the_properties_that_changed(self):
        canvas = self.still_canvas()
        written = []

        class Spy:
            def __init__(self, row):
                self.row = row

            def setProperty(self, name, value):
                written.append((self.row, name, value))

        canvas.items = [Spy(row) for row in range(3)]
        for frames, expected in (
            ([{}, {}, {}], []),
            ([{"rz": 5}, {}, {"value": 40}], [(0, "turnZ", 5), (2, "reading", 40)]),
            ([{"rz": 5}, {}, {"value": 40}], []),
            ([{"rz": 6, "k": 1.2}, {}, {"value": 40}], [(0, "turnZ", 6), (0, "swell", 1.2)]),
            # A property without movement goes back to its rest value.
            ([{"rz": 6}, {}, {"missing": True}], [(0, "swell", 1.0), (2, "missing", True)]),
        ):
            written.clear()
            canvas.show_frames(frames)
            found = [entry for entry in written if entry[1] != "reading" or entry[2] == entry[2]]
            self.assertCountEqual(found, expected)

    def test_live_properties_exist_in_the_scene_with_the_same_rest_value(self):
        canvas = self.still_canvas()
        for item, live in ((canvas.items[0], LIVE_NODE), (canvas.items[2], LIVE_WIDGET)):
            for name, rest in live.values():
                self.assertGreaterEqual(item.metaObject().indexOfProperty(name), 0, name)
                self.assertEqual(str(item.property(name)), str(rest), name)

    def test_movement_follows_its_object_after_an_edit(self):
        canvas = self.still_canvas()
        canvas.mode = "paused"
        with patch.object(canvas.motion, "step", lambda scene, *_: [
                {"rz": 30} if obj["kind"] == "Sphere" else {} for obj in scene["objects"]]):
            canvas.advance(0)
            turns = lambda: [canvas.panel.movable(row).property("turnZ") for row in range(len(self.editor.doc.items))]
            self.assertEqual(turns(), [0, 30, 0])
            objects = self.editor.doc.data["objects"]
            objects.reverse()
            objects.insert(0, objects.pop(1))
            canvas.render_scene(self.editor.doc)
            self.assertEqual(turns(), [30, 0, 0])
            objects.pop()
            canvas.render_scene(self.editor.doc)
            self.assertEqual(turns(), [30, 0])
            canvas.play("stopped")
            self.assertEqual(turns(), [0, 0])

    def test_unavailable_sensor_and_fallback_in_inspector(self):
        v = self.editor
        v.add("Gauge")
        self.pick(v.bindings, "Graphics load")
        self.wait(lambda: v.bindings.reading.text() == "Unavailable")
        self.wait(lambda: v.canvas.frames == [{"missing": True}])
        v.bindings.use_fallback.click()
        v.bindings.fields["fallback"].setValue(35)
        self.wait(lambda: v.canvas.frames[0].get("value") == 35)
        v.undo.click()
        v.undo.click()
        self.assertIsNone(v.doc.data["bindings"][0]["fallback"])
        self.assertFalse(v.bindings.use_fallback.isChecked())

    def test_inspector_edits_ranges_repeat_and_removal(self):
        v = self.editor
        v.add("Sphere")
        for name in motion.presets_for("Sphere"):
            self.pick(v.animations, name)
            self.assertEqual(v.animations.entry["kind"], name)
        v.animations.fields["repeat"].setValue(3)
        self.assertIs(type(v.doc.data["animations"][-1]["repeat"]), int)
        for _ in motion.ANIMATIONS:
            v.animations.remove.click()
        self.assertEqual(v.doc.data["animations"], [])
        self.pick(v.bindings, "Processor load")
        v.bindings.fields["in_low"].setValue(500)
        link = v.doc.data["bindings"][0]
        self.assertLess(link["in_low"], link["in_high"])
        v.bindings.set("source", "cpu.temp")
        link = v.doc.data["bindings"][0]
        self.assertEqual((link["in_low"], link["in_high"], link["out_high"]), (30, 95, 120))
        self.assertFalse(self.errors)

    def test_battery_lowers_frame_rate_and_still_scene_has_no_timer(self):
        v = self.editor
        v.add("Cube")
        self.assertFalse(v.canvas.animation.isActive() or v.canvas.sampling.isActive())
        self.assertFalse(v.playback.isEnabled())
        with patch("studio.power_source", return_value="battery"):
            self.pick(v.animations, "Spin")
            self.wait(lambda: v.canvas.animation.interval() == 100)
            self.assertEqual(v.canvas.sampling.interval(), 3000)
            v.canvas.measure.wait()
        with patch("studio.power_source", return_value="ac"):
            v.canvas.request()
            self.wait(lambda: v.canvas.animation.interval() == 42)
        v.stop.click()
        self.assertFalse(v.canvas.animation.isActive() or v.canvas.sampling.isActive())

    def rendered(self, milliseconds):
        """Frames really drawn, whatever asked for them."""
        count = []
        window = self.editor.canvas.quickWindow()
        window.afterRendering.connect(lambda: count.append(1))
        QTest.qWait(milliseconds)
        window.afterRendering.disconnect()
        return len(count)

    def test_embedded_clip_and_particles_follow_the_frame_limit(self):
        v = self.editor
        with patch("studio.power_source", return_value="battery"):
            v.import_model(fixtures(self.work) / "Turbine.glb")
            self.wait(v.canvas.panel.modelsReady)
            QTest.qWait(400)
            # A stopped scene draws nothing, except the clock tick of a new minute.
            self.assertLessEqual(self.rendered(800), 1)
            first = v.canvas.picture()
            QTest.qWait(300)
            self.assertEqual(v.canvas.picture(), first)
            v.add("Particles")
            QTest.qWait(200)
            self.assertLessEqual(self.rendered(800), 1)
            v.playback.click()
            self.wait(lambda: v.canvas.animation.interval() == 100)
            QTest.qWait(200)
            self.assertIn(self.rendered(2000), range(10, 24))
            self.assertGreater(v.canvas.panel.property("drift"), 0)
            v.stop.click()
            self.assertEqual(v.canvas.panel.property("drift"), 0)
            v.canvas.measure.wait()

    def test_slow_sensor_does_not_freeze_animation(self):
        v = self.editor
        v.add("Cube")
        # The first 3D frame of a process compiles its shaders. Keep it out of the measurement.
        v.canvas.picture()
        QTest.qWait(300)

        def slow(_, names):
            time.sleep(0.6)
            return dict.fromkeys(names, 50)

        with patch("metrics.Sampler.sample", slow):
            self.pick(v.animations, "Spin")
            self.pick(v.bindings, "Processor load")
            self.wait(v.canvas.measure.isRunning)
            start = time.monotonic()
            angle = v.canvas.frames[0]["rz"]
            QTest.qWait(150)
            self.assertLess(time.monotonic() - start, 0.45)
            self.assertNotEqual(v.canvas.frames[0]["rz"], angle)
            # Closing while a sensor is being read must wait for it.
            self.assertTrue(v.canvas.measure.isRunning())
            v.canvas.shutdown()
            self.assertFalse(v.canvas.measure.isRunning())
            v.canvas.measure.done.connect(v.canvas.measured)

    def test_desktop_preview_plays_real_measurements(self):
        v = self.editor
        v.add("Bar")
        self.pick(v.bindings, "Processor load")
        v.simulate.setChecked(True)
        v.stop.click()
        self.load = 77
        v.test_desktop()
        preview = v.preview.findChild(Canvas)
        self.wait(lambda: preview.frames and preview.frames[0].get("value") == 77)
        QTest.keyClick(v.preview, Qt.Key.Key_Escape)
        self.wait(v.isVisible)
        self.assertEqual(v.canvas.mode, "stopped")
