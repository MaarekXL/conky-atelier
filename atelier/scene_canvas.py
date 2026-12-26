"""Draw and animate a scene with Studio.qml, in the Studio, its windows and on the desktop."""

import json
import time
from copy import deepcopy
from pathlib import Path

import language
import metrics
import motion
import performance
import rules
import scene_store as store
import studio
from language import tr
from motion import Motion
from PyQt6.QtCore import QDate, QObject, Qt, QThread, QTime, QTimer, QUrl, pyqtSignal, pyqtSlot
from PyQt6.QtQuickWidgets import QQuickWidget
from reactor import Band

DRIFT = 360 / 76  # particle rotation in degrees per second
# Properties of Studio.qml that follow motion.py, with their value at rest.
LIVE_COMMON = {"x": ("shiftX", 0.0), "y": ("shiftY", 0.0), "z": ("shiftZ", 0.0), "rz": ("turnZ", 0.0),
               "k": ("swell", 1.0), "fade": ("fade", 1.0), "color": ("tint", "")}
LIVE_NODE = {**LIVE_COMMON, "rx": ("turnX", 0.0), "ry": ("turnY", 0.0),
             "emission": ("glow", -1.0), "power": ("gain", 1.0)}
LIVE_WIDGET = {**LIVE_COMMON, "value": ("reading", float("nan")), "text": ("columns", ""),
               "missing": ("missing", False)}


def restless(obj):
    """Whether an object moves on its own."""
    flowing = obj["finish"] in store.FLOWING and obj["kind"] in motion.SHAPES and not obj["original"]
    return obj["visible"] and (obj["kind"] in ("Particles", "Shader") or obj["frames"] > 1 or flowing)


class Measure(QThread):
    """Read sensors away from the interface. A battery can take 100 ms to answer."""

    done = pyqtSignal(object, bool)

    def __init__(self, parent):
        super().__init__(parent)
        self.sampler = metrics.Sampler()
        self.names = ()
        self.primed = set()

    def run(self):
        unplugged = studio.power_source() == "battery"
        # A new counter needs two readings. The others answer at once.
        fresh = {name for name in self.names if metrics.split(name)[0] in metrics.COUNTERS} - self.primed
        if fresh:
            self.sampler.prime(fresh)
            self.primed |= fresh
            self.msleep(350)
        self.done.emit(self.sampler.sample(self.names), unplugged)


class Meshes(QObject):
    """Shapes that Qt Quick 3D does not provide."""

    @pyqtSlot(QObject, result=QObject)
    def ring(self, owner):
        band = Band(46, 8, 7)
        band.setParent(owner)  # freed with its object
        return band


class Canvas(QQuickWidget):
    sampled = pyqtSignal(dict)
    state = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.setResizeMode(QQuickWidget.ResizeMode.SizeRootObjectToView)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAcceptDrops(False)  # the window receives them, a Qt Quick view would swallow them
        self.meshes = Meshes(self)
        self.rootContext().setContextProperty("meshes", self.meshes)
        self.setSource(QUrl.fromLocalFile(str(Path(__file__).with_name("Studio.qml").resolve())))
        self.panel = self.rootObject()
        if self.panel is None:
            raise RuntimeError("\n".join(e.toString() for e in self.errors()))
        self.panel.setProperty("comma", "," if language.current == "fr" else ".")
        self.clock = QTimer(self, interval=1000)
        self.clock.timeout.connect(self.tick)
        self.clock.start()
        self.scene = store.empty()
        self.motion = Motion()
        self.dimmer = rules.Dimmer()
        self.dims = {}
        self.measure = Measure(self)
        self.measure.done.connect(self.measured)
        self.values = {}
        self.awaited = {}
        self.readings = {}
        self.simulated = None
        self.mode = "stopped"
        self.frames = []
        self.items = []
        self.shown = []
        self.last = self.counted = time.monotonic()
        self.unplugged = False
        self.suspended = False
        self.quality = performance.QUALITIES[performance.DEFAULT]
        self.animation = QTimer(self)
        self.animation.setTimerType(Qt.TimerType.PreciseTimer)
        self.animation.timeout.connect(self.animate)
        self.sampling = QTimer(self)
        self.sampling.timeout.connect(self.request)
        self.panel.modelLoaded.connect(self.hold_clips)
        self.panel.rollingChanged.connect(self.schedule, Qt.ConnectionType.QueuedConnection)
        self.tick()

    def play(self, mode):
        """stopped shows the edited pose, paused holds the current frame."""
        if mode == "stopped":
            self.motion.reset()
            self.dimmer.reset()
            self.panel.setProperty("drift", 0)
            self.panel.setProperty("elapsed", 0)
        self.mode = mode
        self.last = self.counted = time.monotonic()
        self.schedule()
        self.advance(0)
        self.state.emit(mode)

    def seek(self, clock, seconds):
        """Pause on one moment of an animation, and of those that share its clock."""
        self.motion.elapsed[clock] = seconds
        self.play("paused")

    def set_quality(self, name):
        self.quality = quality = performance.QUALITIES[name]
        self.panel.setProperty("samples", quality.samples)
        self.panel.setProperty("shadowsAllowed", quality.shadows)
        self.panel.setProperty("particleCount", quality.particles)
        self.panel.setProperty("still", not quality.fps)
        self.schedule()

    def suspend(self, hidden):
        """Stop drawing and measuring while a fullscreen application hides the scene."""
        self.suspended = hidden
        self.last = self.counted = time.monotonic()
        self.schedule()

    def hold_clips(self):
        """Clips embedded in a GLB start on their own, render at full speed and
        add their movement to the scene. Keep the first frame."""
        found = {name: [] for name in ("QQuickTimelineAnimation", "QQuickTimeline")}
        for child in self.panel.findChildren(QObject):
            found.get(child.metaObject().className(), []).append(child)
        for clip in found["QQuickTimelineAnimation"]:
            clip.setProperty("running", False)
        for timeline in found["QQuickTimeline"]:
            timeline.setProperty("currentFrame", 0)

    def ground(self, x, y):
        """Point of the plane z = 0 under a pixel."""
        return self.panel.ground(x, y)

    def animated(self):
        return any(self.scene[key] for key in (*store.MOTION, "rules")) or self.restless() or any(
            obj["scroll"] for obj in self.scene["objects"])

    def restless(self):
        return any(restless(obj) and store.seen(self.scene, obj) for obj in self.scene["objects"])

    def links(self):
        """Everything that needs a reading."""
        return self.scene["bindings"] + self.scene["rules"]

    def lively(self):
        """Whether something moves all the time."""
        links = self.scene["bindings"]
        charts = {obj["id"] for obj in self.scene["objects"] if obj["kind"] == "Chart"}
        return bool(self.scene["animations"]) or self.panel.property("rolling") > 0 or self.restless() or any(
            link["property"].startswith("spin") for link in links) or (
            any(link["smooth"] for link in links) and any(link["target"] in charts for link in links))

    def continuous(self):
        """A scene that only shows readings is drawn when they arrive, not between them."""
        return self.lively() or bool(self.scene["rules"]) or any(link["smooth"] for link in self.scene["bindings"])

    def schedule(self):
        """Run timers only for a scene that needs them."""
        rate = performance.frame_rate(self.quality.fps, self.unplugged)
        moving = self.mode == "playing" and self.continuous() and rate > 0 and not self.suspended
        if not moving:
            self.animation.stop()
        elif not self.animation.isActive() or self.animation.interval() != round(1000 / rate):
            self.last = time.monotonic()
            self.animation.start(round(1000 / rate))
        links = self.links()
        self.readings = self.awaited | {link["id"]: self.values[link["source"]] for link in links if link["source"] in self.values}
        if self.suspended or (not links and not moving):
            self.sampling.stop()
            return
        delay = 3000 if self.unplugged else 1000
        if not self.sampling.isActive() or self.sampling.interval() != delay:
            self.sampling.start(delay)
            self.request()
        elif len(self.readings) < len(links):
            self.request()

    def request(self, hidden=False):
        """The power source sets the frame rate even without a system link."""
        if (self.isVisible() or hidden) and not self.measure.isRunning():
            self.measure.names = {link["source"] for link in self.links()}
            self.measure.start()

    def prepare(self):
        """Before the window appears: a dash for each reading until the sensors answer, never the values of the Studio.

        A rule waits for its first reading by itself."""
        self.awaited = dict.fromkeys(link["id"] for link in self.scene["bindings"])
        self.request(hidden=True)

    def measured(self, values, unplugged):
        self.values, self.unplugged = values, unplugged
        self.schedule()
        if self.mode != "paused" and not self.animation.isActive():
            self.advance(self.sampling.interval() / 1000)
        self.sampled.emit(self.readings)

    def shutdown(self):
        # A late reading must not restart the timers.
        self.mode, self.scene = "stopped", store.empty()
        for timer in (self.clock, self.animation, self.sampling):
            timer.stop()
        self.measure.done.disconnect()
        self.measure.wait()

    def pretend(self, source):
        """The simulated reading of a rule, in the usual range of its measurement."""
        low, high = metrics.METRICS[metrics.split(source)[0]][2:]
        return low + self.simulated * (high - low)

    def inputs(self):
        if self.simulated is None:
            return self.readings
        return {
            link["id"]: self.readings.get(link["id"]) if link["property"] == "text"
            else link["in_low"] + self.simulated * (link["in_high"] - link["in_low"])
            for link in self.scene["bindings"]
        } | {entry["id"]: self.pretend(entry["source"]) for entry in self.scene["rules"]}

    def animate(self):
        now = time.monotonic()
        # A long interruption must not make the scene jump.
        elapsed, self.last = min(now - self.last, 0.25), now
        if self.isVisible():
            self.panel.setProperty("drift", (self.panel.property("drift") + elapsed * DRIFT) % 360)
            self.panel.setProperty("elapsed", self.panel.property("elapsed") + elapsed)
            self.advance(elapsed)
            if not self.motion.moving and not self.dimmer.moving and not self.lively():
                self.animation.stop()  # everything has reached its reading, the next one starts it again

    def advance(self, elapsed):
        step = self.motion.step if self.quality.fps else self.motion.still
        frames = [] if self.mode == "stopped" else step(self.scene, elapsed, self.inputs())
        dims = {}
        # Nothing is drawn while everything is still: the wait of a rule goes on.
        now = time.monotonic()
        waited, self.counted = max(elapsed, now - self.counted), now
        if frames and self.scene["rules"]:
            dims = self.dimmer.step(self.scene["rules"], elapsed, self.inputs(), not self.quality.fps, waited)
            for obj, frame in zip(self.scene["objects"], frames):
                if obj["id"] in dims:
                    frame["fade"] = frame.get("fade", 1) * dims[obj["id"]]
        self.dim(dims)
        self.frames = frames
        self.show_frames(frames)

    def dim(self, dims):
        """Fade the groups, the planes and the theme. The objects follow their frame."""
        if dims != self.dims:
            self.dims = dims
            self.panel.setProperty("dims", dims)

    def show_frames(self, frames):
        """Write only the properties that changed. A still object costs nothing."""
        objects = self.scene["objects"]
        frames = frames or [{}] * len(objects)
        if not self.items:
            self.items = [self.panel.movable(row) for row in range(len(objects))]
            self.shown = [None] * len(objects)
        for row, (item, old, new) in enumerate(zip(self.items, self.shown, frames)):
            if new != old:
                live = LIVE_WIDGET if objects[row]["kind"] in store.WIDGETS else LIVE_NODE
                for key in live if old is None else old.keys() | new.keys():
                    if key in live and (old is None or old.get(key) != new.get(key)):
                        name, rest = live[key]
                        item.setProperty(name, new.get(key, rest))
        self.shown = frames

    def tick(self):
        self.panel.setProperty("stamp", QTime.currentTime().toString("HH:mm"))
        self.panel.setProperty("dateText", QDate.currentDate().toString("dd/MM/yyyy"))

    @staticmethod
    def knots(scene):
        """The groups that fade as one picture. Such a group stands where its closest object is."""
        faded = scene["veils"].keys() | {entry["target"] for entry in scene["rules"]}
        found = {}
        for i, obj in enumerate(scene["objects"]):
            if obj["group"] in faded and obj["kind"] in store.WIDGETS:
                a, b, c, d = store.box(obj)
                last = found.get(obj["group"])
                e, f, g, h = last["box"] if last else (a, b, c, d)
                found[obj["group"]] = {"key": obj["group"], "plane": obj["plane"], "at": i,
                                       "box": [min(a, e), min(b, f), max(c, g), max(d, h)]}
        return list(found.values())

    def render_scene(self, doc):
        data = deepcopy(doc.data)
        for obj in data["objects"]:
            obj["overlay"] = obj["kind"] in store.WIDGETS
            obj["visible"], obj["locked"] = store.seen(data, obj), store.held(data, obj)
            for key in ("model", "texture"):
                if obj[key]:
                    obj[key] = doc.assets.address(obj[key])
        data["letters"] = [doc.assets.address(path) for path in data["typeface"].get("files", ())]
        data["knots"] = self.knots(doc.data)
        data["sheer"] = store.sheer(doc.data)
        self.panel.setProperty("payload", json.dumps(data, allow_nan=False))
        self.panel.setProperty("current", doc.current)
        # A scene on the desktop has no selection.
        chosen = [i for i in doc.selected if i < len(doc.data["objects"])] if doc.current >= 0 else []
        self.panel.setProperty("selection", doc.frame(chosen) if chosen and doc.flat else [])
        self.panel.setProperty("fixed", any(store.held(doc.data, doc.items[i]) for i in chosen))
        self.scene = doc.data
        self.items = []  # the objects may have been created again
        self.schedule()
        self.advance(0)

    def picture(self):
        if not self.panel.modelsReady():
            raise ValueError(tr("Wait for the 3D models to load or remove the unreadable model."))
        previous = self.panel.property("clean")
        self.panel.setProperty("clean", True)
        dims, self.dims = self.dims, None
        self.dim({})
        self.show_frames([])
        try:
            frame = self.grabFramebuffer()
            if any(veil["blur"] or veil["feather"] for veil in self.scene["veils"].values()) or any(
                    obj["blur"] or obj["feather"] for obj in self.scene["objects"]):
                for _ in range(2):  # an effect inside another one is one image late
                    frame = self.grabFramebuffer()
            if frame.isNull():
                raise ValueError(tr("The 3D preview could not be loaded."))
            size = self.scene["size"]
            if self.panel.property("framed"):
                # Only what the desktop window shows.
                scale = min(frame.width() / size[0], frame.height() / size[1])
                wide, high = (max(1, round(side * scale)) for side in size)
                frame = frame.copy((frame.width() - wide) // 2, (frame.height() - high) // 2, wide, high)
            return frame
        finally:
            self.panel.setProperty("clean", previous)
            self.dim(dims)
            self.show_frames(self.frames)
