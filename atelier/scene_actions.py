"""Small undoable document. A mouse gesture commits exactly one snapshot."""

import math
import uuid
from copy import deepcopy

import scene_store as store


def clamp(value, low, high):
    return round(max(low, min(high, value)), 3)


def angle(value):
    return round((value + 180) % 360 - 180, 3)


class Document:
    def __init__(self, data, assets):
        self.data = data
        self.assets = assets
        self.selected = [0] if self.items else []
        self.undo_stack, self.redo_stack = [], []
        self.snapping = False
        self.flat = False  # front view: no depth, and objects align with each other
        self.guides = []
        self.drag = None

    @property
    def items(self):
        return self.data["objects"]

    @property
    def current(self):
        return self.selected[-1] if self.selected else -1

    def select(self, rows):
        rows = list(dict.fromkeys(r for r in rows if 0 <= r < len(self.items)))
        groups = {self.items[r]["group"] for r in rows} - {""}
        self.selected = [i for i, o in enumerate(self.items) if o["group"] in groups and i not in rows] + rows

    def snapshot(self):
        return deepcopy(self.data), self.selected.copy()

    def commit(self, before):
        if self.data == before[0]:
            return
        ids = {obj["id"] for obj in self.items}
        for key in ("animations", "bindings"):
            self.data[key] = [entry for entry in self.data[key] if entry["target"] in ids]
        try:
            self.assets.verify(self.data)
        except (ValueError, KeyError, TypeError):
            self.data, self.selected = before
            raise
        self.undo_stack.append(before)
        del self.undo_stack[:-80]
        self.redo_stack.clear()

    def history(self, redo=False):
        source, target = self.undo_stack, self.redo_stack
        if redo:
            source, target = target, source
        if source:
            target.append(self.snapshot())
            self.data, self.selected = source.pop()

    def add(self, obj):
        self.insert([obj])

    def insert(self, objects, bindings=(), then=None):
        """One undoable step. then can still adjust the whole scene."""
        before = self.snapshot()
        self.items.extend(objects)
        self.data["bindings"].extend(bindings)
        self.selected = list(range(len(self.items) - len(objects), len(self.items)))
        if then:
            then(self.data)
        self.commit(before)

    def align(self, objects, changes, reach):
        """Move a selection a little further, onto the lines of the other objects and of the window."""
        chosen = [objects[i] for i in self.selected]
        groups = {obj["group"] for obj in chosen} - {""}
        others = [o for i, o in enumerate(objects) if i not in self.selected and o["group"] not in groups]
        boxes = [store.box(obj) for obj in chosen]
        edges = [f(b[i] for b in boxes) for i, f in enumerate((min, min, max, max))]
        anchor = objects[self.current]
        self.guides = []
        for n, axis in enumerate("xy"):
            if axis not in changes:
                continue
            moved = changes[axis] - anchor[axis]
            own = [edges[n] + moved, (edges[n] + edges[n + 2]) / 2 + moved, edges[n + 2] + moved]
            lines = [0.0]
            for b in store.boxes(others):
                lines += b[n], (b[n] + b[n + 2]) / 2, b[n + 2]
            gap, line = min(((line - value, line) for line in lines for value in own), key=lambda pair: abs(pair[0]))
            if abs(gap) <= reach:
                changes[axis] += gap
                self.guides.append([axis, line])
            elif self.snapping:
                changes[axis] = round(changes[axis] / 5) * 5
        return changes

    def action(self, mode):
        if not self.selected:
            return
        before = self.snapshot()
        if mode == "delete":
            self.items[:] = [o for i, o in enumerate(self.items) if i not in self.selected]
            self.select([min(self.current, len(self.items) - 1)])
        elif mode == "duplicate":
            groups, selection = {}, []
            for i in self.selected:
                obj = deepcopy(self.items[i])
                obj["id"] = uuid.uuid4().hex
                for key in ("animations", "bindings"):
                    self.data[key].extend(
                        {**deepcopy(entry), "id": uuid.uuid4().hex, "target": obj["id"]}
                        for entry in self.data[key].copy()
                        if entry["target"] == self.items[i]["id"]
                    )
                if obj["group"]:
                    obj["group"] = groups.setdefault(obj["group"], uuid.uuid4().hex)
                obj["name"] = obj["name"][:115] + " 2"
                obj["x"] = min(2000, obj["x"] + 15)
                selection.append(len(self.items))
                self.items.append(obj)
            self.selected = selection
        elif mode in ("group", "ungroup"):
            group = uuid.uuid4().hex if mode == "group" else ""
            for i in self.selected:
                self.items[i]["group"] = group
        elif mode in ("x", "y", "z"):
            for i in self.selected:
                self.items[i][mode] = self.items[self.current][mode]
        elif mode in ("up", "down"):
            swaps = range(1, len(self.items)) if mode == "up" else range(len(self.items) - 2, -1, -1)
            for i in swaps:
                j = i + (-1 if mode == "up" else 1)
                if i in self.selected and j not in self.selected:
                    self.items[i], self.items[j] = self.items[j], self.items[i]
                    self.selected[self.selected.index(i)] = j
        self.commit(before)

    def transform(self, original, changes):
        """Apply deltas around the active layer's origin, including grouped layers."""
        anchor = original[self.current]
        for idx in self.selected:
            old, obj = original[idx], self.items[idx]
            for key, value in changes.items():
                axis = key[-1]
                delta = value - anchor[key]
                if key.startswith("r"):
                    a, b = {"x": "yz", "y": "zx", "z": "xy"}[axis]
                    sa, ca = math.sin(math.radians(delta)), math.cos(math.radians(delta))
                    va, vb = obj[a] - anchor[a], obj[b] - anchor[b]
                    obj[a] = clamp(anchor[a] + va * ca - vb * sa, -2000, 2000)
                    obj[b] = clamp(anchor[b] + va * sa + vb * ca, -2000, 2000)
                    obj[key] = angle(old[key] + delta)
                elif key.startswith("s"):
                    ratio = max(0.01, value) / anchor[key]
                    obj[key] = clamp(old[key] * ratio, 0.01, 20)
                    obj[axis] = clamp(anchor[axis] + (old[axis] - anchor[axis]) * ratio, -2000, 2000)
                else:
                    obj[key] = clamp(old[key] + delta, -2000, 2000)

    def begin(self, row, mode, axis, extend):
        if mode not in ("camera", "pan", "zoom"):
            if extend and row >= 0:
                rows = self.selected.copy()
                if row in rows:
                    group = self.items[row]["group"]
                    rows = [i for i in rows if i != row and not (group and self.items[i]["group"] == group)]
                else:
                    rows.append(row)
                self.select(rows)
                self.drag = None
                return
            if row < 0:
                self.selected = []
                mode = "camera"
            elif row not in self.selected:
                self.select([row])
            elif row != self.current:
                self.selected.remove(row)
                self.selected.append(row)
        self.drag = (self.snapshot(), mode, axis)

    def motion(self, dx, dy, size):
        if not self.drag:
            return
        self.guides = []
        before, mode, axis = self.drag
        scene = before[0]
        self.data = deepcopy(scene)
        cam = self.data["camera"]
        step = 241 / max(1, size) / cam["zoom"]
        if mode == "camera":
            cam.update(yaw=angle(cam["yaw"] - dx * 0.45), pitch=clamp(cam["pitch"] - dy * 0.45, -89.5, 89.5))
        elif mode == "zoom":
            cam["zoom"] = clamp(cam["zoom"] * 1.15 ** max(-50, min(50, dy)), 0.2, 12)
        elif mode == "pan":
            cam.update(
                panX=clamp(cam["panX"] - dx * step, -100000, 100000),
                panY=clamp(cam["panY"] + dy * step, -100000, 100000),
            )
        elif self.selected and (dx or dy):
            obj = scene["objects"][self.current]
            movement = {"x": dx, "y": -dy, "z": (dy - dx) * 0.707, "": dx - dy}[axis]
            if mode == "move":
                if axis:
                    offsets = {axis: movement * step}
                else:
                    yaw, pitch = (math.radians(cam[k]) for k in ("yaw", "pitch"))
                    depth = (obj["x"] * math.sin(yaw) + obj["z"] * math.cos(yaw)) * math.cos(pitch) - obj[
                        "y"
                    ] * math.sin(pitch)
                    unit = step * max(0.05, 1 - depth * cam["zoom"] / 350)
                    offsets = {
                        "x": unit * (dx * math.cos(yaw) - dy * math.sin(pitch) * math.sin(yaw)),
                        "y": -unit * dy * math.cos(pitch),
                        "z": -unit * (dx * math.sin(yaw) + dy * math.sin(pitch) * math.cos(yaw)),
                    }
                if self.flat:
                    offsets.pop("z", None)
                changes = {k: obj[k] + v for k, v in offsets.items()}
                snap = 5
            elif mode == "rotate":
                key = "r" + (axis or "z")
                changes = {key: obj[key] + movement * 0.7}
                snap = 15
            else:
                changes = {"s" + k: obj["s" + k] * max(0.01, 1 + movement / 100) for k in (axis or "xyz")}
                snap = 0.1
            if self.flat and mode == "move":
                changes = self.align(scene["objects"], changes, 5 * step)
            elif self.snapping:
                changes = {k: round(v / snap) * snap for k, v in changes.items()}
            self.transform(scene["objects"], changes)

    def end(self):
        if self.drag:
            before, _, _ = self.drag
            self.drag = None
            self.guides = []
            self.commit(before)
