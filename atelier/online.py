"""Requests to the few services Atelier uses, always in the background. None of them holds an identifier."""

import http.client
import ipaddress
import json
import os
import threading
import time
import urllib.parse
import urllib.request
from pathlib import Path

ADDRESS = "https://api.ipify.org"  # answers with the address that sent the request, and nothing else
CONSENT = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "conky-atelier" / "public-address"


def download(address, limit, **query):
    """The bytes of an answer. One larger than the limit is refused."""
    if query:
        address += "?" + urllib.parse.urlencode(query)
    request = urllib.request.Request(address, headers={"User-Agent": "ConkyAtelier"})
    try:
        with urllib.request.urlopen(request, timeout=10) as answer:
            data = answer.read(limit + 1)
    except http.client.HTTPException as error:  # an answer cut short is not an OSError
        raise OSError(str(error)) from error
    if len(data) > limit:
        raise ValueError("Answer too large")
    return data


def fetch(address, **query):
    """The answer of a service, as data."""
    return json.loads(download(address, 1 << 18, **query))


class Feed:
    """The last answer of a service about one subject. It is only asked while something reads it."""
    PAUSE, RETRY, OLD = 30 * 60, 5 * 60, 3 * 60 * 60

    def __init__(self, clock=time.monotonic):
        self.clock = clock
        self.lock = threading.Lock()
        self.known = self.thread = self.where = None
        self.received = self.due = 0

    def subject(self):
        """What to ask about, or None to ask nothing."""
        raise NotImplementedError

    def ask(self, where):
        """The answer. Any usual error means that there is none."""
        raise NotImplementedError

    def read(self):
        """The last answer, or None before it, without a subject or when it is too old."""
        with self.lock:
            where, now = self.subject(), self.clock()
            if where != self.where:
                self.where, self.known, self.due = where, None, now
            if where and now >= self.due and not (self.thread and self.thread.is_alive()):
                self.due = now + self.RETRY
                self.thread = threading.Thread(target=self.refresh, args=(where,), daemon=True)
                self.thread.start()
            return self.known if self.known and now - self.received < self.OLD else None

    def refresh(self, where):
        try:
            answer = self.ask(where)
        except (OSError, ValueError, KeyError, IndexError, TypeError, StopIteration):
            return  # the next try comes in five minutes
        with self.lock:
            if where == self.where:
                self.known, self.received = answer, self.clock()
                self.due = self.received + self.PAUSE


def allowed():
    """Whether the user accepted that Atelier asks for the public address. A scene cannot decide it."""
    return CONSENT.exists()


def allow(wanted):
    if wanted:
        CONSENT.parent.mkdir(parents=True, exist_ok=True)
        CONSENT.touch()
    else:
        CONSENT.unlink(missing_ok=True)


class PublicAddress(Feed):
    """The address other computers see. It is asked again as soon as the network changes, for a VPN or another Wi-Fi."""

    def __init__(self, network, clock=time.monotonic):
        super().__init__(clock)
        self.network = network

    def subject(self):
        return self.network() if allowed() else None

    def ask(self, where):
        return str(ipaddress.ip_address(download(ADDRESS, 64).decode("ascii", "strict").strip()))
