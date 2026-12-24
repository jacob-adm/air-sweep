# SPDX-License-Identifier: Apache-2.0
"""air-sweep: list the aircraft near a point, once, and exit."""
import argparse
import json
import sys

from . import __version__
from .scan import sweep
from .source import Source

USAGE = """\
air-sweep [--json] [--airborne] [--radius KM] [--limit N] [--routes N] [--timeout S] LAT LON
       air-sweep mcp
       air-sweep --version"""

COMPASS = ("N", "NE", "E", "SE", "S", "SW", "W", "NW")


def _bounded(kind, low, high, what):
    def parse(text):
        try:
            value = kind(text)
        except ValueError:
            value = None
        if value is None or not low <= value <= high:
            raise argparse.ArgumentTypeError("%s must be %s to %s" % (what, low, high))
        return value
    return parse


def parser():
    p = argparse.ArgumentParser(
        prog="air-sweep", usage=USAGE,
        description="List the aircraft near a point right now, nearest first, and exit. "
                    "Exits 0 with aircraft, 1 with none, 2 on an error.")
    p.add_argument("lat", metavar="LAT", type=_bounded(float, -90, 90, "LAT"),
                   help="latitude in decimal degrees, north positive")
    p.add_argument("lon", metavar="LON", type=_bounded(float, -180, 180, "LON"),
                   help="longitude in decimal degrees, east positive")
    p.add_argument("--json", action="store_true", help="print one air-scan/1 object")
    p.add_argument("--airborne", action="store_true",
                   help="leave out aircraft the source reports on the ground")
    p.add_argument("--radius", metavar="KM", default=15.0,
                   type=_bounded(float, 1, 250, "--radius"), help="radius in km (default 15)")
    p.add_argument("--limit", metavar="N", default=20, type=_bounded(int, 1, 500, "--limit"),
                   help="list at most the N nearest aircraft (default 20)")
    p.add_argument("--routes", metavar="N", default=0, type=_bounded(int, 0, 20, "--routes"),
                   help="look up the listed route of the N nearest callsigns (default 0, none)")
    p.add_argument("--timeout", metavar="S", default=15.0,
                   type=_bounded(float, 1, 120, "--timeout"),
                   help="seconds to wait for each request (default 15)")
    p.add_argument("--version", action="version", version="air-sweep %s" % __version__)
    return p


def line(craft):
    """One aircraft as TAB-separated text; a field the source did not give is `-`."""
    def show(value):
        return "-" if value is None else str(value)
    route = craft["route"]
    ends = route and [route["from"]["iata"] or route["from"]["icao"],
                      route["to"]["iata"] or route["to"]["icao"]]
    return "\t".join([
        craft["callsign"] or craft["hex"],
        "%.1f" % craft["distance_km"],
        "%s %d" % (COMPASS[int((craft["bearing_deg"] + 22.5) // 45) % 8], craft["bearing_deg"]),
        "ground" if craft["on_ground"] else show(craft["altitude_ft"]),
        show(craft["speed_kt"]),
        show(craft["type"]),
        "%s-%s" % tuple(ends) if ends and all(ends) else "-",
    ])


def main(argv=None, source=None, out=None, err=None):
    argv = sys.argv[1:] if argv is None else argv
    out, err = out or sys.stdout, err or sys.stderr
    if argv[:1] == ["mcp"] and len(argv) == 1:
        from . import mcp
        return mcp.serve(sys.stdin.buffer, out, source or Source())
    args = parser().parse_args(argv)
    result = sweep(source or Source(timeout=args.timeout), args.lat, args.lon,
                   args.radius, args.limit, args.routes, args.airborne)
    if args.json:
        json.dump(result, out, indent=2)
        out.write("\n")
    else:
        for craft in result["aircraft"]:
            out.write(line(craft) + "\n")
        for error in result["errors"]:
            err.write("air-sweep: %s\n" % error["message"])
    return result["exit"]


def run():
    sys.exit(main())
