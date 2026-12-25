"""Fade an object, a group, a plane or the whole theme while a reading meets a condition."""

import uuid

import metrics
from portable import check, valid_id

WHENS = ("above", "below", "between", "missing")
MAX_RULES = 64
FADE = 0.8  # seconds from full to nothing
AROUND = {"time.clock": 24}  # these start again: from 22 to 7 goes through midnight
RANGES = {"level": (-1_000_000, 1_000_000), "until": (-1_000_000, 1_000_000), "opacity": (0, 100), "wait": (0, 3600)}
# The conditions proposed first: source, condition, level, end, opacity, wait.
READY = {
    "Nothing is playing": ("media.playing", "below", 1, 1, 0, 5),
    "At night, from 22:00 to 7:00": ("time.clock", "between", 22, 7, 40, 0),
    "The processor is quiet": ("cpu.load", "below", 60, 60, 30, 5),
    "The processor is cool": ("cpu.temp", "below", 70, 70, 30, 5),
    "The memory is mostly free": ("memory.used", "below", 75, 75, 30, 5),
    "The battery is well charged": ("battery.charge", "above", 30, 100, 30, 5),
}


def rule(source, target, when="below", level=None, until=None, opacity=30, wait=5):
    low, high = metrics.METRICS[metrics.split(source)[0]][2:]
    level = round(low + 0.7 * (high - low), 1) if level is None else level
    return dict(id=uuid.uuid4().hex, target=target, source=source, when=when, level=level,
                until=high if until is None else until, opacity=opacity, wait=wait)


def ready(name, target):
    source, *values = READY[name]
    return rule(source, target, *values)


def validate(rules, targets):
    check(isinstance(rules, list) and len(rules) <= MAX_RULES)
    ids, fields = set(), rule("cpu.load", "").keys()
    for entry in rules:
        check(isinstance(entry, dict) and entry.keys() == fields)
        valid_id(entry["id"])
        check(entry["id"] not in ids)
        ids.add(entry["id"])
        check(isinstance(entry["target"], str) and entry["target"] in targets)
        check(metrics.valid(entry["source"]) and not metrics.is_text(entry["source"]) and entry["when"] in WHENS)
        for key, (low, high) in RANGES.items():
            check(type(entry[key]) in (int, float) and low <= entry[key] <= high)


def met(entry, reading):
    """Whether the condition holds. A missing sensor meets only the condition made for it."""
    if entry["source"] == "media.playing" and reading is None and entry["when"] != "missing":
        reading = 0  # no player is open
    if entry["when"] == "missing" or reading is None:
        return entry["when"] == "missing" and reading is None
    level, until = entry["level"], entry["until"]
    if entry["when"] == "between":
        if level > until and entry["source"] in AROUND:
            return reading >= level or reading < until
        return level <= reading < until
    return reading > level if entry["when"] == "above" else reading < level


class Dimmer:
    """Opacity of each target from 0 to 1. It fades after the wait and comes back at once."""

    def __init__(self):
        self.reset()

    def reset(self):
        self.held, self.levels = {}, {}
        self.moving = False

    def step(self, rules, dt, readings, still=False, waited=None):
        """readings maps the identifier of a rule to a number or None. A rule without an entry waits for its first one.
        waited is the time since the last step when nothing was drawn meanwhile."""
        waited = dt if waited is None else waited
        goals = {}
        for entry in rules:
            uid = entry["id"]
            goals.setdefault(entry["target"], 1)
            if uid not in readings:
                continue
            if not met(entry, readings[uid]):
                self.held[uid] = 0
                continue
            # A scene that starts shows at once what has been true for a while.
            self.held[uid] = self.held[uid] + waited if uid in self.held else entry["wait"]
            if self.held[uid] >= entry["wait"]:
                goals[entry["target"]] = min(goals[entry["target"]], entry["opacity"] / 100)
        known = {entry["id"] for entry in rules if entry["id"] in readings}
        started = {entry["target"] for entry in rules if entry["id"] in known}
        self.held = {uid: seconds for uid, seconds in self.held.items() if uid in known}
        self.moving = False
        levels = {}
        for target, goal in goals.items():
            last = self.levels.get(target, goal)
            reach = 1 if still or target not in self.levels else dt / FADE
            levels[target] = goal if abs(goal - last) <= reach else last + (reach if goal > last else -reach)
            self.moving |= levels[target] != goal
        self.levels = {target: level for target, level in levels.items() if target in started}
        return levels
