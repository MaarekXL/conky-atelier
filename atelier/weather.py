"""Weather of the city chosen in the settings. Without a city, nothing is sent or downloaded."""

import json
import os
import tempfile
from pathlib import Path

from language import tr
from online import Feed, fetch

PLACE = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "conky-atelier" / "weather.json"
FORECAST = "https://api.open-meteo.com/v1/forecast"
SEARCH = "https://geocoding-api.open-meteo.com/v1/search"
# Name of a measurement, and where the service gives it.
CURRENT = {"temp": "temperature_2m", "feels": "apparent_temperature", "humidity": "relative_humidity_2m",
           "wind": "wind_speed_10m", "code": "weather_code", "day": "is_day"}
DAILY = {"high": "temperature_2m_max", "low": "temperature_2m_min", "rain": "precipitation_probability_max"}
# Codes of the World Meteorological Organization, up to each limit.
SKIES = ((0, "Clear sky", "☀"), (2, "Partly cloudy", "☁"), (3, "Overcast", "☁"), (48, "Fog", "≡"), (57, "Drizzle", "☂"),
         (67, "Rain", "☂"), (77, "Snow", "❄"), (82, "Showers", "☂"), (86, "Snow showers", "❄"), (99, "Thunderstorm", "⚡"))
NIGHT = "☾"


def search(name, language):
    """Cities with this name: title, name, latitude and longitude."""
    found = fetch(SEARCH, name=name, count=8, language=language).get("results", [])
    return [(", ".join(filter(None, (city["name"], city.get("admin1"), city.get("country")))), city["name"],
             float(city["latitude"]), float(city["longitude"])) for city in found]


def place():
    """The chosen city, or None."""
    try:
        data = json.loads(PLACE.read_text())
        name, latitude, longitude = str(data["name"]), float(data["latitude"]), float(data["longitude"])
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return (name, latitude, longitude) if abs(latitude) <= 90 and abs(longitude) <= 180 else None


def choose(name=None, latitude=0, longitude=0):
    """Keep a city, to about one kilometer. Without a name, forget it."""
    if name is None:
        PLACE.unlink(missing_ok=True)
        return
    PLACE.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=PLACE.parent, delete=False) as out:
        json.dump({"name": name, "latitude": round(latitude, 2), "longitude": round(longitude, 2)}, out)
    os.replace(out.name, PLACE)


def sky(code, day):
    """Text and symbol of a code."""
    _, name, symbol = next(entry for entry in SKIES if code <= entry[0])
    return tr(name), symbol if day or code > 2 else NIGHT


class Weather(Feed):
    """One request every half hour, while a scene shows the weather. Old news is hidden after three hours."""

    def subject(self):
        return place()

    def ask(self, where):
        answer = fetch(FORECAST, latitude=where[1], longitude=where[2], current=",".join(CURRENT.values()),
                       daily=",".join(DAILY.values()), forecast_days=1, timezone="auto")
        found = {key: float(answer["current"][name]) for key, name in CURRENT.items()}
        found.update((key, float(answer["daily"][name][0])) for key, name in DAILY.items())
        found["sky"], found["icon"] = sky(found["code"], found["day"])
        return {**found, "city": where[0]}


SERVICE = Weather()  # shared by every reader of the program
