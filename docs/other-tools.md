# Other tools

## termradar

[termradar](https://github.com/rusty3699/termradar) (MIT) is where the idea for air-sweep comes
from. It is a live radar for the terminal: after a first-run setup that turns a place name into
a location, it redraws a radar view and a list of nearby aircraft every few seconds until it is
stopped. It reads positions from adsb.lol, or from OpenSky on request, and routes from ADSBDB.

air-sweep was written from that idea and from the public documentation of the same two data
services. It shares no code with termradar.

| | termradar | air-sweep |
| --- | --- | --- |
| Made for | A person watching a terminal | An agent or a script making one call |
| Runs | Until stopped, refreshing | Once, then exits |
| Location | Place name, looked up and saved | Latitude and longitude, given each time |
| Output | A drawn radar and panels | TAB-separated text, one JSON object, or an MCP tool result |
| Saved state | A configuration file | None |
| Position sources | adsb.lol, OpenSky | adsb.lol |
| Routes | Looked up for the nearest aircraft | Off unless asked for with `--routes` |
| Python | 3.11 or later | 3.9 or later |

Use termradar to watch the sky from a terminal. Use air-sweep when a program needs the answer.

## MCP servers for aircraft data

Two other MCP servers for aircraft data were tried next to air-sweep on 2026-12-05, each
installed from PyPI into a clean Python 3.12 container and asked over stdio for the aircraft
near the same point. What follows is what was observed that day, nothing more.

### skyglance

[skyglance](https://pypi.org/project/skyglance/) 0.2.1 (MIT) installed and ran without a key.
Its server lists 24 tools, among them `whats_overhead`, `nearest_aircraft`, `track_flight`,
`airport_activity`, `military_aircraft` and `sighting_history`. `whats_overhead` with a
latitude, a longitude, a radius in nautical miles and a limit answered with JSON as text: the
aircraft in the air, each with distance, bearing, altitude and speed, and also an elevation
angle, a direction to look in, and the position sources that saw it (adsb.fi and adsb.lol in
that answer).

| | skyglance | air-sweep |
| --- | --- | --- |
| MCP tools | 24 | 1 |
| Also a command with text output | Not tried | Yes |
| Installed with it | 29 other packages | Nothing |
| Python | 3.10 or later | 3.9 or later |
| Position sources in the answer | adsb.fi, adsb.lol | adsb.lol |
| Result of a nearby call | JSON as text | One `air-scan/1` object, as text and as `structuredContent` |
| Radius | Nautical miles | Kilometres |

Use skyglance when an agent should answer many kinds of questions about aircraft. Use
air-sweep when one call with a fixed, documented result and no dependencies is enough.

### flight-tracker-mcp

[flight-tracker-mcp](https://pypi.org/project/flight-tracker-mcp/) 0.1.0 (MIT) describes itself
as an MCP server on the OpenSky Network API. `pip install flight-tracker-mcp` did not complete:
it requires `opensky-api`, and PyPI had no package of that name. It was therefore not run, and
this page says nothing about what it does.
