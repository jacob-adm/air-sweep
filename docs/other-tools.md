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

Other MCP servers for aircraft positions exist, among them
[skyglance](https://pypi.org/project/skyglance/) and
[flight-tracker-mcp](https://pypi.org/project/flight-tracker-mcp/). They have not been run next
to air-sweep yet, so this page says nothing about them beyond their names.
