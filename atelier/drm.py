"""How busy a graphics card is, from the counters the Linux drivers keep for each program.

Intel publishes no figure for the whole card. Its drivers count the work of each program in /proc/*/fdinfo, as
https://docs.kernel.org/gpu/drm-usage-stats.html describes. Only the programs of the same user can be read.
"""

import os

PAUSE = 5  # seconds between two searches for programs that use a card


class Usage:
    def __init__(self, proc, clock):
        self.proc, self.clock = proc, clock
        self.files, self.searched = [], None
        self.last = {}

    def search(self):
        """Files opened on a graphics card."""
        found = []
        for program in filter(str.isdigit, os.listdir(self.proc)):
            folder = self.proc / program
            try:
                opened = os.listdir(folder / "fd")
            except OSError:  # it has just stopped, or belongs to someone else
                continue
            for name in opened:
                try:
                    if os.readlink(folder / "fd" / name).startswith("/dev/dri/"):
                        found.append(folder / "fdinfo" / name)
                except OSError:
                    continue
        return found

    def clients(self):
        """Counters of each program and card, once even when several files lead to the same ones."""
        if self.searched is None or self.clock() - self.searched >= PAUSE:
            self.files, self.searched = self.search(), self.clock()
        found = {}
        for path in self.files:
            try:
                lines = path.read_text().splitlines()
            except OSError:
                continue
            fields = {key: value.strip() for key, _, value in (line.partition(":") for line in lines)}
            if "drm-client-id" in fields:
                found[fields.get("drm-pdev", ""), fields["drm-client-id"]] = fields
        return found

    @staticmethod
    def engines(fields):
        """Time or cycles spent by each engine, with the cycles elapsed when the driver gives them."""
        for key, value in fields.items():
            for prefix, whole in (("drm-engine-", None), ("drm-cycles-", "drm-total-cycles-")):
                name = key.removeprefix(prefix)
                if name == key or name.startswith("capacity-"):
                    continue
                total = float(fields[whole + name]) if whole and whole + name in fields else None
                if whole is None or total is not None:
                    yield name, float(value.split()[0]), total, float(fields.get("drm-engine-capacity-" + name, 1))

    def counted(self, device):
        """Whether the driver of this card keeps such counters. Those of virtual machines do not."""
        return bool(self.last.get(device))

    def load(self, device):
        """Percentage of the busiest engine since the last reading, or None the first time."""
        now, readings = self.clock(), {}
        for (card, client), fields in self.clients().items():
            if card == device:
                for name, used, total, capacity in self.engines(fields):
                    readings[client, name] = used, total, capacity
        last = self.last.get(device)
        if last and now - last[0] < 0.2:
            return last[2]
        busy = {}
        if last:
            for key, (used, total, capacity) in readings.items():
                if key in last[1]:
                    before, start, _ = last[1][key]
                    span = (now - last[0]) * 1e9 if total is None else total - start
                    if span > 0:
                        busy[key[1]] = busy.get(key[1], 0) + 100 * max(0, used - before) / span / capacity
        value = min(100.0, max(busy.values(), default=0.0)) if last and readings else None
        self.last[device] = (now, readings, value) if readings else None
        return value
