"""Wait for a service without freezing its window."""

import threading

from PyQt6.QtCore import QObject, pyqtSignal


class Background(QObject):
    """Requests in the background. It outlives a window closed before the answer."""

    done = pyqtSignal(object, object)  # what was asked, and the answer or None

    def start(self, subject, function, *args):
        threading.Thread(target=self.run, args=(subject, function, args), daemon=True).start()

    def run(self, subject, function, args):
        try:
            answer = function(*args)
        except (OSError, ValueError, KeyError, IndexError, TypeError, AttributeError):
            answer = None
        self.done.emit(subject, answer)
