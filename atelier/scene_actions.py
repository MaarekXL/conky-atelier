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
        self.selected = [0] if self.items and not store.held(data, self.items[0]) else []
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

    def select(self, rows, alone=False):
        """Choose objects with their groups. alone reaches one object inside its group."""
        rows = list(dict.fromkeys(r for r in rows if 0 <= r < len(self.items)))
        if alone:
            self.selected = rows
            return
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
        self.stack()
        store.tidy(self.data)
        used = {obj["group"] for obj in self.items}
        self.data["groups"] = {key: name for key, name in self.data["groups"].items() if key in used}
        try:
            self.assets.verify(self.data)
        except (ValueError, KeyError, TypeError):
            self.data, self.selected = before
            raise
        self.undo_stack.append(before)
        del self.undo_stack[:-80]
        self.redo_stack.clear()

    def stack(self):
        """Keep the objects of a plane together, from the back to the front. A group stays in one plane."""
        homes = {}
        for i in (*self.selected, *range(len(self.items))):
            if i < len(self.items) and self.items[i]["group"]:
                homes.setdefault(self.items[i]["group"], self.items[i]["plane"])
        for obj in self.items:
            obj["plane"] = homes.get(obj["group"], obj["plane"])
        order = sorted(range(len(self.items)), key=lambda i: store.PLANES.index(self.items[i]["plane"]))
        if order != list(range(len(order))):
            self.selected = [order.index(i) for i in self.selected if i < len(order)]
            self.items[:] = [self.items[i] for i in order]

    def move_to(self, rows, plane, near=-1, ahead=True):
        """Send objects to a plane, with their groups, just in front of or behind the object near. -1 is the top of the plane."""
        groups = {self.items[i]["group"] for i in rows} - {""}
        within = near >= 0 and near not in rows and groups == {self.items[near]["group"]}  # a new order inside one group
        if not within:
            rows = [i for i, obj in enumerate(self.items) if i in rows or obj["group"] in groups]
            if near >= 0 and near not in rows and self.items[near]["group"]:
                same = [i for i, obj in enumerate(self.items) if obj["group"] == self.items[near]["group"]]
                near = max(same) if ahead else min(same)
        if near in rows:
            return
        was = self.snapshot()
        moved, chosen = [self.items[i] for i in rows], [self.items[i]["id"] for i in self.selected]
        target = self.items[near] if near >= 0 else None
        for obj in moved:
            obj["plane"] = plane
        rest = [obj for i, obj in enumerate(self.items) if i not in rows]
        place = len(rest) if target is None else rest.index(target) + ahead
        self.items[:] = rest[:place] + moved + rest[place:]
        rows = {obj["id"]: i for i, obj in enumerate(self.items)}
        self.selected = [rows[uid] for uid in chosen]
        self.commit(was)

    def set_plane(self, plane, key, on):
        """Show, hide or lock a plane. Its objects keep their own state."""
        was = self.snapshot()
        self.data["planes"][plane] = {**store.OPEN, **self.data["planes"].get(plane, {}), key: on}
        self.commit(was)

    def veil(self, target, key, value):
        """Fade a group, a plane or the whole theme."""
        was = self.snapshot()
        self.data["veils"][target] = {**store.VEIL, **self.data["veils"].get(target, {}), key: value}
        self.commit(was)

    def history(self, redo=False):
        source, target = self.undo_stack, self.redo_stack
        if redo:
            source, target = target, source
        if source:
            target.append(self.snapshot())
            self.data, self.selected = source.pop()

    def add(self, obj):
        self.insert([obj])

    def insert(self, objects, bindings=(), then=None, animations=(), groups=None, fading=None):
        """One undoable step. then can still adjust the whole scene."""
        before = self.snapshot()
        self.items.extend(objects)
        self.data["bindings"].extend(bindings)
        self.data["animations"].extend(animations)
        self.data["groups"].update(groups or {})
        if fading:
            self.data["veils"].update(fading["veils"])
            self.data["rules"] = self.data["rules"] + fading["rules"]
        self.selected = list(range(len(self.items) - len(objects), len(self.items)))
        if then:
            then(self.data)
        self.commit(before)

    def units(self):
        """The chosen objects, one list for each group and each object alone."""
        found = {}
        for i in sorted(self.selected):
            found.setdefault(self.items[i]["group"] or self.items[i]["id"], []).append(i)
        return list(found.values())

    def inside(self):
        """Whether the choice is one object of a larger group."""
        group = self.items[self.current]["group"] if len(self.selected) == 1 else ""
        return bool(group) and sum(obj["group"] == group for obj in self.items) > 1

    def frame(self, rows=None, objects=None):
        """Left, bottom, right and top of the chosen objects, or None."""
        objects = self.items if objects is None else objects
        found = [store.box(objects[i]) for i in (self.selected if rows is None else rows)]
        return [f(b[i] for b in found) for i, f in enumerate((min, min, max, max))] if found else None

    def fit_frame(self, objects, new):
        """Give the chosen objects another frame. objects are the ones before the change."""
        old = self.frame(objects=objects)
        across, up = ((new[i + 2] - new[i]) / max(0.01, old[i + 2] - old[i]) for i in (0, 1))
        for i in self.selected:
            was, obj = objects[i], self.items[i]
            turned = abs(was["rz"]) % 180 > 45 and abs(was["rz"]) % 180 < 135
            wide, high = (up, across) if turned else (across, up)
            obj["sx"], obj["sy"] = clamp(was["sx"] * wide, 0.01, 20), clamp(was["sy"] * high, 0.01, 20)
            obj["x"] = clamp(new[0] + (was["x"] - old[0]) * across, -2000, 2000)
            obj["y"] = clamp(new[1] + (was["y"] - old[1]) * up, -2000, 2000)

    def shift_unit(self, rows, x, y):
        for i in rows:
            obj = self.items[i]
            obj["x"], obj["y"] = clamp(obj["x"] + x, -2000, 2000), clamp(obj["y"] + y, -2000, 2000)

    def line_up(self, mode):
        """Align several objects with the last one chosen, or a single one with the window."""
        units = self.units()
        wide, high = store.view(self.data)
        target = [-wide / 2, -high / 2, wide / 2, high / 2]
        if len(units) > 1:
            target = self.frame(next(unit for unit in units if self.current in unit))
        for unit in units:
            a, b, c, d = self.frame(unit)
            self.shift_unit(unit, *{
                "left": (target[0] - a, 0), "right": (target[2] - c, 0), "center": ((target[0] + target[2] - a - c) / 2, 0),
                "bottom": (0, target[1] - b), "top": (0, target[3] - d), "middle": (0, (target[1] + target[3] - b - d) / 2),
            }[mode])

    def spread(self, across):
        """Leave the same space between three objects or more. The first and the last one stay in place."""
        low = 0 if across else 1
        units = sorted((self.frame(unit), unit) for unit in self.units())
        units.sort(key=lambda entry: entry[0][low])
        if len(units) < 3:
            return
        room = units[-1][0][low + 2] - units[0][0][low]
        gap = (room - sum(box[low + 2] - box[low] for box, _ in units)) / (len(units) - 1)
        at = units[0][0][low]
        for box, unit in units:
            step = at - box[low]
            self.shift_unit(unit, *((step, 0) if across else (0, step)))
            at += box[low + 2] - box[low] + gap

    def restack(self, mode):
        """Move the chosen objects in the drawing order. A step jumps over a whole group."""
        chosen = sorted(self.selected)
        kept = [i for i in range(len(self.items)) if i not in self.selected]
        ahead = mode in ("front", "forward")
        # An object moves inside its plane.
        near = [i for i in kept if self.items[i]["plane"] == self.items[self.current]["plane"]]
        beyond = [i for i in near if (i > chosen[-1] if ahead else i < chosen[0])]
        if mode in ("front", "back"):
            place = 0 if not near else kept.index(near[-1]) + 1 if ahead else kept.index(near[0])
        elif beyond:
            near = beyond[0] if ahead else beyond[-1]
            group = self.items[near]["group"]
            if group and group != self.items[self.current]["group"]:
                near = (max if ahead else min)(i for i in beyond if self.items[i]["group"] == group)
            place = kept.index(near) + ahead
        else:
            return
        order = kept[:place] + chosen + kept[place:]
        current = self.selected.copy()
        self.items[:] = [self.items[i] for i in order]
        self.selected = [order.index(i) for i in current]

    def nudge(self, x, y):
        before = self.snapshot()
        self.shift_unit(self.selected, x, y)
        self.commit(before)

    def align(self, objects, changes, reach):
        """Move a selection a little further, onto the lines of the other objects and of the window."""
        chosen = [objects[i] for i in self.selected]
        groups = {obj["group"] for obj in chosen} - {""}
        others = [o for i, o in enumerate(objects) if i not in self.selected and o["group"] not in groups and store.seen(self.data, o)]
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

    def stretch(self, objects, corner, dx, dy):
        """Drag a side or a corner of the frame. A corner keeps the proportions."""
        old = self.frame(objects=objects)
        new = list(old)
        for letter, i, move in (("w", 0, dx), ("s", 1, dy), ("e", 2, dx), ("n", 3, dy)):
            if letter in corner:
                new[i] += move
                if self.snapping:
                    new[i] = round(new[i] / 5) * 5
        for i in (0, 1):  # a side never crosses the other one
            if new[i + 2] - new[i] < 1:
                low = ("w", "s")[i] in corner
                new[i if low else i + 2] = new[i + 2] - 1 if low else new[i] + 1
        if len(corner) == 2:
            ratio = max((new[i + 2] - new[i]) / max(0.01, old[i + 2] - old[i]) for i in (0, 1))
            for i, low in ((0, "w" in corner), (1, "s" in corner)):
                side = (old[i + 2] - old[i]) * ratio
                new[i], new[i + 2] = (old[i + 2] - side, old[i + 2]) if low else (old[i], old[i] + side)
        self.fit_frame(objects, new)

    def turn(self, objects, dx, dy, stem):
        """Turn the frame around its centre. Its handle, at the end of a stem, follows the pointer."""
        a, b, c, d = self.frame(objects=objects)
        across, up = (a + c) / 2, (b + d) / 2
        turned = -math.degrees(math.atan2(dx, (d - b) / 2 + stem + dy))
        if self.snapping:
            turned = round(turned / 15) * 15
        sa, ca = math.sin(math.radians(turned)), math.cos(math.radians(turned))
        for i in self.selected:
            was, obj = objects[i], self.items[i]
            x, y = was["x"] - across, was["y"] - up
            obj["x"], obj["y"] = clamp(across + x * ca - y * sa, -2000, 2000), clamp(up + x * sa + y * ca, -2000, 2000)
            obj["rz"] = angle(was["rz"] + turned)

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
                    name = self.data["groups"].get(obj["group"])
                    obj["group"] = groups.setdefault(obj["group"], uuid.uuid4().hex)
                    if name:
                        self.data["groups"][obj["group"]] = name[:115] + " 2"
                    veil = self.data["veils"].get(self.items[i]["group"])
                    if veil:
                        self.data["veils"][obj["group"]] = veil.copy()
                self.data["rules"] += [{**entry, "id": uuid.uuid4().hex, "target": obj["id"]}
                                       for entry in self.data["rules"] if entry["target"] == self.items[i]["id"]]
                obj["name"] = obj["name"][:115] + " 2"
                obj["x"] = min(2000, obj["x"] + 15)
                selection.append(len(self.items))
                self.items.append(obj)
            for old, new in groups.items():
                self.data["rules"] += [{**entry, "id": uuid.uuid4().hex, "target": new}
                                       for entry in self.data["rules"] if entry["target"] == old]
            self.selected = selection
        elif mode in ("group", "ungroup"):
            group = uuid.uuid4().hex if mode == "group" else ""
            for i in self.selected:
                self.items[i].update(group=group, plane=self.items[self.current]["plane"])
        elif mode in ("x", "y", "z"):
            for i in self.selected:
                self.items[i][mode] = self.items[self.current][mode]
        elif mode in ("lock", "unlock"):
            for i in self.selected:
                self.items[i]["locked"] = mode == "lock"
        elif mode in ("left", "center", "right", "top", "middle", "bottom"):
            self.line_up(mode)
        elif mode in ("spread x", "spread y"):
            self.spread(mode == "spread x")
        elif mode in ("front", "back", "forward", "backward"):
            self.restack(mode)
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
            if row < 0 and mode not in ("size", "turn"):
                self.selected = []
                if self.flat:
                    self.drag = None
                    return
                mode = "camera"
            elif row not in self.selected:
                near = self.inside() and self.items[row]["group"] == self.items[self.current]["group"]
                self.select([row], alone=near)  # stay in the group that was opened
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
        elif mode == "turn":
            if self.selected and (dx or dy):
                self.turn(scene["objects"], dx * step, -dy * step, 20 * step)
        elif mode == "size":
            if self.selected and (dx or dy):
                self.stretch(scene["objects"], axis, dx * step, -dy * step)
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
