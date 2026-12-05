# SPDX-License-Identifier: Apache-2.0
"""Build an air-scan/1 result: the aircraft near a point, nearest first.

Everything a source answers is untrusted. A callsign is whatever an aircraft transmits and a
route is whatever a public database holds, so each field is kept only if it has the shape the
field allows; anything else becomes null, and an aircraft without a usable address or position
is left out.
"""
import datetime
import math
import re
import unicodedata

from . import __version__
from .source import SourceError

FORMAT = "air-scan/1"
EARTH_KM = 6371.0088
EMERGENCIES = ("general", "lifeguard", "minfuel", "nordo", "unlawful", "downed", "reserved")

_HEX = re.compile(r"~?[0-9a-f]{6}\Z")
_CALLSIGN = re.compile(r"[A-Z0-9]{1,8}\Z")
_REGISTRATION = re.compile(r"[A-Z0-9-]{1,10}\Z")
_TYPE = re.compile(r"[A-Z0-9]{1,4}\Z")
_SQUAWK = re.compile(r"[0-7]{4}\Z")
_IATA = re.compile(r"[A-Z0-9]{3}\Z")
_ICAO = re.compile(r"[A-Z0-9]{4}\Z")


# --- geometry ---------------------------------------------------------------------------------

def distance_km(lat1, lon1, lat2, lon2):
    """Great-circle distance between two points, in kilometres."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = (math.sin((p2 - p1) / 2) ** 2
         + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2)
    return 2 * EARTH_KM * math.asin(min(1.0, math.sqrt(a)))


def bearing_deg(lat1, lon1, lat2, lon2):
    """Initial bearing from the first point to the second, in degrees from true north."""
    p1, p2, dl = math.radians(lat1), math.radians(lat2), math.radians(lon2 - lon1)
    y = math.sin(dl) * math.cos(p2)
    x = math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl)
    return math.degrees(math.atan2(y, x)) % 360.0


# --- reading untrusted fields -----------------------------------------------------------------

def _word(value, pattern):
    """VALUE stripped, if it is a string of the shape PATTERN allows; else None."""
    if not isinstance(value, str):
        return None
    value = value.strip()
    return value if pattern.match(value) else None


def _number(value, low, high):
    """VALUE, if it is a finite number from LOW to HIGH; else None."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return value if low <= value <= high else None


def _whole(value, low, high):
    value = _number(value, low, high)
    return None if value is None else int(round(value))


def _label(value):
    """A name from the route database as one printable line of at most 80 characters."""
    if not isinstance(value, str):
        return None
    value = "".join(" " if unicodedata.category(ch)[0] in "CZ" else ch for ch in value)
    value = " ".join(value.split())[:80]
    return value or None


def _aircraft(item, lat, lon):
    """One aircraft record from a position-source item, or None if it cannot be placed."""
    if not isinstance(item, dict):
        return None
    address = _word(item.get("hex"), _HEX)
    alat, alon = _number(item.get("lat"), -90, 90), _number(item.get("lon"), -180, 180)
    if address is None or alat is None or alon is None:
        return None
    on_ground = item.get("alt_baro") == "ground"
    emergency = item.get("emergency")
    age = _number(item.get("seen_pos"), 0, 86400)
    track = _whole(item.get("track"), 0, 360)
    return {
        "hex": address,
        "callsign": _word(item.get("flight"), _CALLSIGN),
        "registration": _word(item.get("r"), _REGISTRATION),
        "type": _word(item.get("t"), _TYPE),
        "lat": round(alat, 5),
        "lon": round(alon, 5),
        "distance_km": round(distance_km(lat, lon, alat, alon), 1),
        "bearing_deg": int(round(bearing_deg(lat, lon, alat, alon))) % 360,
        "altitude_ft": None if on_ground else _whole(item.get("alt_baro"), -2000, 150000),
        "on_ground": on_ground,
        "speed_kt": _whole(item.get("gs"), 0, 5000),
        "track_deg": None if track is None else track % 360,
        "vertical_rate_fpm": _whole(item.get("baro_rate"), -100000, 100000),
        "squawk": _word(item.get("squawk"), _SQUAWK),
        "emergency": emergency if emergency in EMERGENCIES else None,
        "position_age_s": None if age is None else round(age, 1),
        "route": None,
    }


def _airport(value):
    if not isinstance(value, dict):
        return None
    return {"iata": _word(value.get("iata_code"), _IATA),
            "icao": _word(value.get("icao_code"), _ICAO),
            "name": _label(value.get("name"))}


def _route(payload):
    """The route record in a route-source answer, or None if it holds no usable one."""
    try:
        found = payload["response"]["flightroute"]
        airline = found.get("airline")
    except (KeyError, TypeError, AttributeError):
        return None
    origin, destination = _airport(found.get("origin")), _airport(found.get("destination"))
    if origin is None or destination is None:
        return None
    return {"airline": _label(airline.get("name")) if isinstance(airline, dict) else None,
            "from": origin, "to": destination}


def _observed(payload):
    """The source's own time of the answer as an ISO 8601 UTC string, or None."""
    now = _number(payload.get("now"), 0, 4e12)
    if now is None:
        return None
    moment = datetime.datetime.fromtimestamp(int(now) // 1000, datetime.timezone.utc)
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


# --- one sweep --------------------------------------------------------------------------------

def sweep(source, lat, lon, radius_km=15.0, limit=20, routes=5, airborne=False):
    """One air-scan/1 object for the aircraft within RADIUS_KM of LAT, LON.

    The nearest LIMIT aircraft are listed; the nearest ROUTES of them that have a callsign get
    a route lookup. With AIRBORNE, aircraft the source reports on the ground are left out
    before anything is counted. A source that cannot be read is an entry in errors, never a silent gap:
    with any error the exit is 2, otherwise 0 with aircraft and 1 with none.
    """
    aircraft, in_range, observed_at, errors = [], 0, None, []
    try:
        payload = source.positions(lat, lon, radius_km)
        if not isinstance(payload, dict) or not isinstance(payload.get("ac"), list):
            raise SourceError("%s did not answer with an aircraft list" % source.positions_name)
        observed_at = _observed(payload)
        found = [a for a in (_aircraft(item, lat, lon) for item in payload["ac"])
                 if a is not None and a["distance_km"] <= radius_km
                 and not (airborne and a["on_ground"])]
        found.sort(key=lambda a: (a["distance_km"], a["hex"]))
        in_range, aircraft = len(found), found[:limit]
    except SourceError as exc:
        errors.append({"message": str(exc)})
    for craft in [a for a in aircraft if a["callsign"]][:routes]:
        try:
            answer = source.route(craft["callsign"])
        except SourceError as exc:
            # One failed lookup ends the lookups: the rest would ask the same failing source.
            errors.append({"message": "routes not looked up: %s" % exc})
            break
        if answer is not None:
            craft["route"] = _route(answer)
    return {
        "format": FORMAT,
        "tool": {"name": "air-sweep", "version": __version__},
        "target": {"lat": lat, "lon": lon, "radius_km": radius_km, "airborne_only": airborne},
        "source": source.positions_name,
        "observed_at": observed_at,
        "exit": 2 if errors else (0 if aircraft else 1),
        "in_range": in_range,
        "aircraft": aircraft,
        "errors": errors,
    }
