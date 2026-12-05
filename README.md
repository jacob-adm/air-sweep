# air-sweep

air-sweep answers one question, once: which aircraft are near this point right now? It lists
the aircraft within a radius of a latitude and longitude, nearest first, with distance, bearing,
altitude, speed, callsign, type and, where a public database holds one, the route. Then it exits.

It is made to be called by a coding agent or a script, not watched by a person. There is no
setup step, no saved state and no screen to redraw. The same sweep is a command with text
output, one JSON object with `--json`, and an MCP tool with `air-sweep mcp`.

It only reports what its sources say. Positions come from [adsb.lol](https://adsb.lol), which
collects them from receivers run by volunteers, and routes come from
[ADSBDB](https://www.adsbdb.com), looked up by callsign. A callsign is whatever an aircraft
transmits and nobody checks it, so each field is kept only if it has the shape that field
allows, and a source that cannot be read is an error, never an empty sky.

The idea comes from [termradar](https://github.com/rusty3699/termradar), a live radar for the
terminal. air-sweep shares no code with it; see [Other tools](docs/other-tools.md).

## Example output

A made-up sky of four aircraft (the data the tests use; none of them exists):

```text
4ca002	0.2	NW 309	ground	3	A21N	-
TST101	4.8	NW 314	5200	240	A320	AAA-BBB
4ca005	5.6	S 180	12000	-	-	-
TST707	7.5	NE 27	30000	452	B738	-
```

Each line is `callsign TAB km TAB bearing TAB feet TAB knots TAB type TAB route`. An aircraft
with no usable callsign is named by its 24-bit address, and a field the source did not give is
`-`. With `--json` the same sweep is one `air-scan/1` object; [Commands](docs/commands.md) shows
it in full.

## Requirements

- Python 3.9 or later, standard library only.
- HTTPS access to `api.adsb.lol` and, unless routes are turned off, `api.adsbdb.com`. Neither
  needs a key. Without one, adsb.lol allows 500 requests a day from one network address, and a
  sweep is one of them.

## Install

From a clone:

```
git clone https://github.com/jacob-adm/air-sweep
cd air-sweep
pip install .
```

pip installs `air-sweep` as a console script. Check the install:

```sh
air-sweep --version
```

```text
air-sweep 0.1.0
```

Without installing, it also runs from a clone as `python3 -m air_sweep`.

## How it works

1. **Ask for positions.** One request to adsb.lol for the point and the radius. The source
   takes whole nautical miles, so the radius is rounded up.
2. **Check each aircraft.** An item without a 24-bit address or a position is left out. Every
   other field is kept only if it has the shape the field allows; otherwise it is null.
3. **Measure and sort.** Distance is the great-circle distance from the point to the position
   under the aircraft, and bearing is the direction from the point to the aircraft. Anything
   outside the radius asked for is dropped, and with `--airborne` so is anything the source
   reports on the ground. The rest is sorted nearest first, and the nearest `--limit` are listed.
4. **Look up routes.** For the nearest `--routes` aircraft that have a callsign, one request
   each to ADSBDB. A callsign it does not know has no route.
5. **Read the result.** Like `grep`, the command exits 0 when it lists aircraft, 1 when there
   are none and 2 on an error. With `--json` the object is printed in all three cases.

## Commands

```
air-sweep [--json] [--airborne] [--radius KM] [--limit N] [--routes N] [--timeout S] LAT LON   list the aircraft near a point
air-sweep mcp                                                                                 serve the same sweep as an MCP tool over stdio
```

See [Commands](docs/commands.md) for the arguments, both outputs, the result format, the MCP
tool and the exit status.

## Quick start

Aircraft within 25 km of a point, as text:

```sh
air-sweep --radius 25 51.47 -0.45
```

Only what is in the air, which matters near an airport, where aircraft on the ground would
otherwise fill the list:

```sh
air-sweep --airborne --radius 25 51.47 -0.45
```

The ten nearest as one object, without route lookups:

```sh
air-sweep --json --limit 10 --routes 0 51.47 -0.45
```

As an MCP server, in the configuration of an agent that starts servers over stdio:

```json
{"mcpServers": {"air-sweep": {"command": "air-sweep", "args": ["mcp"]}}}
```

## Documentation

- [For coding agents](docs/AGENTS.md): how an agent runs a sweep, reads the result and reports it.
- [Commands](docs/commands.md): arguments, options, both outputs, the `air-scan/1` format, the
  MCP tool, exit status and errors.
- [Limitations and security](docs/limitations-and-security.md): what a sweep cannot see, what
  it sends and to whom, and how it treats what comes back.
- [Other tools](docs/other-tools.md): termradar, and where each of the two fits.
- [Contributing](CONTRIBUTING.md): running the tests and contributing a change.
- [Reporting a vulnerability](SECURITY.md)

## License

Apache License 2.0; see [LICENSE](LICENSE).
