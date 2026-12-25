"""Weather and music readings. Nothing leaves the computer: the service and the players are simulated."""

import http.client
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

import media
import metric_picker
import metrics
import online
import weather
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QMessageBox
from weather_dialog import CityDialog

ANSWER = {"current": {"temperature_2m": 10.5, "apparent_temperature": 8.4, "relative_humidity_2m": 83,
                      "wind_speed_10m": 10.2, "weather_code": 0, "is_day": 0},
          "daily": {"temperature_2m_max": [13.9], "temperature_2m_min": [6.3], "precipitation_probability_max": [40]}}


class WeatherCase(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.now, self.answer, self.asked = 1000.0, ANSWER, []

        def fetch(address, **query):
            self.asked.append((address, query))
            if isinstance(self.answer, Exception):
                raise self.answer
            return self.answer

        self.service = weather.Weather(lambda: self.now)
        for patcher in (patch.object(weather, "PLACE", Path(folder.name) / "conky-atelier/weather.json"),
                        patch.object(weather, "fetch", fetch), patch.object(weather, "SERVICE", self.service)):
            patcher.start()
            self.addCleanup(patcher.stop)

    def read(self):
        self.service.read()
        if self.service.thread:
            self.service.thread.join()
        return self.service.read()


class WeatherTests(WeatherCase):
    def test_nothing_is_asked_without_a_city(self):
        self.assertIsNone(self.read())
        self.assertFalse(metrics.Sampler().available("weather.temp"))
        weather.PLACE.parent.mkdir()
        for text in ("", "[]", '{"name": "x"}', '{"name": "x", "latitude": 200, "longitude": 0}'):
            weather.PLACE.write_text(text)
            self.assertIsNone(self.read())
        self.assertEqual(self.asked, [])

    def test_one_request_every_half_hour(self):
        weather.choose("Lille", 50.63391, 3.05512)
        found = self.read()
        self.assertEqual((found["temp"], found["high"], found["rain"], found["city"]), (10.5, 13.9, 40, "Lille"))
        self.assertEqual((found["sky"], found["icon"]), ("Clear sky", "☾"))
        _, query = self.asked[0]
        self.assertEqual((query["latitude"], query["longitude"]), (50.63, 3.06))  # about one kilometer
        self.assertFalse({"Lille", "name"} & {*query, *map(str, query.values())})
        self.now += weather.Weather.PAUSE - 1
        self.read()
        self.assertEqual(len(self.asked), 1)
        self.now += 2
        self.read()
        self.assertEqual(len(self.asked), 2)

    def test_the_last_answer_stays_for_three_hours(self):
        weather.choose("Lille", 50.6, 3.1)
        self.read()
        for self.answer in (OSError("offline"), {"current": {}}, ValueError("not JSON")):
            self.now += weather.Weather.PAUSE
            self.assertEqual(self.read()["temp"], 10.5)
        asked = len(self.asked)
        self.now += 10
        self.read()
        self.assertEqual(len(self.asked), asked)  # no hurry after a failure
        self.now += weather.Weather.OLD
        self.assertIsNone(self.read())

    def test_another_city_is_read_at_once(self):
        weather.choose("Lille", 50.6, 3.1)
        self.read()
        weather.choose("Nice", 43.7, 7.3)
        self.assertEqual((self.read()["city"], len(self.asked)), ("Nice", 2))
        weather.choose()
        self.assertIsNone(self.read())
        self.assertEqual(len(self.asked), 2)

    def test_every_measurement_has_a_reading(self):
        weather.choose("Lille", 50.6, 3.1)
        self.read()
        names = [name for name in (*metrics.METRICS, *metrics.TEXTS) if name.startswith("weather.")]
        values = metrics.Sampler().sample(names)
        self.assertNotIn(None, values.values())
        self.assertTrue(all(isinstance(values[name], str) == metrics.is_text(name) for name in names))
        self.assertEqual(set(metrics.Sampler(root="/nowhere").sample(names).values()), {None})

    def test_every_code_has_a_text(self):
        for code in (0, 1, 2, 3, 45, 48, 51, 57, 61, 67, 71, 77, 80, 82, 85, 86, 95, 99):
            self.assertTrue(all(weather.sky(code, 1)))


class NetworkTests(unittest.TestCase):
    def test_an_answer_cut_short_is_a_network_error(self):
        with patch("urllib.request.urlopen") as opened:
            opened.return_value.__enter__.return_value.read.side_effect = http.client.IncompleteRead(b"{")
            self.assertRaises(OSError, online.fetch, weather.FORECAST)

    def test_a_large_answer_is_refused(self):
        with patch("urllib.request.urlopen") as opened:
            opened.return_value.__enter__.return_value.read.side_effect = lambda size: b"1" * size
            self.assertRaises(ValueError, online.download, "https://example.org", 64)


class AddressTests(unittest.TestCase):
    """203.0.113.0/24 and 2001:db8::/32 are reserved for examples."""

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.now, self.answer, self.asked = 1000.0, b"203.0.113.7\n", []
        self.network = ("eth0", "192.168.1.2")

        def download(address, limit, **query):
            self.asked.append((address, query))
            return self.answer

        self.service = online.PublicAddress(lambda: self.network, lambda: self.now)
        for patcher in (patch.object(online, "CONSENT", Path(folder.name) / "conky-atelier/public-address"),
                        patch.object(online, "download", download), patch.object(metrics, "PUBLIC", self.service)):
            patcher.start()
            self.addCleanup(patcher.stop)

    def read(self):
        metrics.Sampler().sample(["net.public"])
        if self.service.thread:
            self.service.thread.join()
        return metrics.Sampler().sample(["net.public"])["net.public"]

    def test_nothing_is_asked_without_consent(self):
        self.assertIsNone(self.read())
        self.assertFalse(metrics.Sampler().available("net.public"))
        online.allow(True)
        self.assertIsNone(metrics.Sampler(root="/nowhere").sample(["net.public"])["net.public"])
        self.assertEqual(self.asked, [])
        self.assertEqual((self.read(), self.asked), ("203.0.113.7", [(online.ADDRESS, {})]))
        online.allow(False)
        self.assertIsNone(self.read())
        self.assertEqual(len(self.asked), 1)

    def test_a_new_network_is_asked_at_once_and_a_wrong_answer_ignored(self):
        online.allow(True)
        self.read()
        self.now += online.Feed.PAUSE - 1
        self.assertEqual((self.read(), len(self.asked)), ("203.0.113.7", 1))
        self.network, self.answer = ("tun0", "10.8.0.2"), b"2001:db8::1"
        self.assertEqual((self.read(), len(self.asked)), ("2001:db8::1", 2))
        for self.answer in (b"<html>", b"\xff", b""):
            self.network = ("wlan0", str(self.answer))
            self.assertIsNone(self.read())
        self.network = None
        self.assertIsNone(self.read())
        self.assertEqual(len(self.asked), 5)

    def test_the_question_comes_once_and_only_for_this_reading(self):
        buttons = QMessageBox.StandardButton
        with patch("metric_picker.QMessageBox.question", return_value=buttons.No) as question:
            self.assertTrue(metric_picker.agree(None, "net.address"))
            question.assert_not_called()
            self.assertFalse(metric_picker.agree(None, "net.public"))
            question.return_value = buttons.Yes
            self.assertTrue(metric_picker.agree(None, "net.public"))
            self.assertTrue(metric_picker.agree(None, "net.public"))
            self.assertEqual(question.call_count, 2)
        self.assertEqual(self.asked, [])


class CityTests(WeatherCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def search(self, dialog, name):
        dialog.name.setText(name)
        dialog.button.click()
        for _ in range(100):
            QTest.qWait(10)
            if dialog.button.isEnabled():
                return

    def test_a_city_is_found_kept_and_removed(self):
        self.answer = {"results": [dict(name="Lille", admin1="Hauts-de-France", country="France", latitude=50.63, longitude=3.05),
                                   dict(name="Lille", country="Belgium", latitude=51.24, longitude=4.82)]}
        dialog = CityDialog()
        self.assertFalse(dialog.keep.isEnabled() or dialog.forget.isEnabled())
        self.search(dialog, " ")
        self.assertEqual(self.asked, [])
        self.search(dialog, "Lille")
        self.assertEqual([dialog.list.item(i).text() for i in range(2)], ["Lille, Hauts-de-France, France", "Lille, Belgium"])
        dialog.list.setCurrentRow(1)
        dialog.save()
        self.assertEqual(weather.place(), ("Lille", 51.24, 4.82))
        dialog = CityDialog()
        self.assertIn("Lille", dialog.state.text())
        dialog.forget.click()
        self.assertIsNone(weather.place())

    def test_a_failed_search_is_explained(self):
        dialog = CityDialog()
        for self.answer, text in ((OSError(), "did not answer"), ({"results": None}, "did not answer"), ({}, "No city")):
            self.search(dialog, "Lille")
            self.assertIn(text, dialog.state.text())
            self.assertFalse(dialog.keep.isEnabled())
        dialog.reject()

    def test_the_window_can_be_closed_during_a_search(self):
        answer, ready = {"results": []}, threading.Event()
        with patch.object(weather, "fetch", lambda *_, **__: ready.wait(5) and answer):
            dialog = CityDialog()
            dialog.found = self.fail
            dialog.name.setText("Lille")
            dialog.button.click()
            self.assertFalse(dialog.button.isEnabled())
            dialog.reject()
            dialog.deleteLater()
            del dialog
            QTest.qWait(20)
            ready.set()
            QTest.qWait(80)


class MediaTests(unittest.TestCase):
    def sample(self, **players):
        """players gives the properties of each one."""
        def ask(_, service, path, interface, method, *arguments):
            if method == "ListNames":
                return ["org.freedesktop.DBus", *(media.PREFIX + name for name in players)]
            return players[service.removeprefix(media.PREFIX)]

        with patch.object(media, "ask", ask), patch.object(media, "bus"):
            return metrics.Sampler().sample(["media.title", "media.artist", "media.progress", "media.playing"])

    def test_the_player_that_plays_comes_first(self):
        paused = dict(PlaybackStatus="Paused", Metadata={"xesam:title": "One"})
        playing = dict(PlaybackStatus="Playing", Position=50, Metadata={"xesam:title": "Two\n", "xesam:artist": ["A", "B"],
                                                                         "mpris:length": 200})
        self.assertEqual([*self.sample(first=paused, second=playing).values()], ["Two", "A, B", 25, 1])
        self.assertEqual([*self.sample(first=paused, second=None).values()], ["One", " ", None, 0])

    def test_silence_is_not_a_missing_sensor(self):
        self.assertEqual([*self.sample().values()], ["Nothing is playing", " ", None, None])
        self.assertEqual(self.sample(odd=dict(Metadata=None, Position=None))["media.title"], "Nothing is playing")


if __name__ == "__main__":
    unittest.main()
