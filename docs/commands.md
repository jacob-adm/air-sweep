# Commands

```
air-sweep [--json] [--airborne] [--radius KM] [--limit N] [--routes N] [--timeout S] LAT LON
air-sweep mcp
air-sweep --version
```

## air-sweep LAT LON

Lists the aircraft near a point at the moment it runs, nearest first, and exits.

`LAT` and `LON` are decimal degrees, north and east positive: `51.47 -0.45`. A negative number
needs no quoting or `--`.

| Option | Default | Allowed | Meaning |
| --- | --- | --- | --- |
| `--json` | off | | Print one `air-scan/1` object instead of text |
| `--airborne` | off | | Leave out aircraft the source reports on the ground, before counting and before `--limit` |
| `--radius KM` | 15 | 1 to 250 | Radius around the point, in kilometres |
| `--limit N` | 20 | 1 to 500 | List at most the N nearest aircraft |
| `--routes N` | 0 | 0 to 20 | Look up the listed route of the N nearest aircraft that have a callsign; with 0 the route source is not contacted |
| `--timeout S` | 15 | 1 to 120 | Seconds to wait for each request |
| `--version` | | | Print `air-sweep VERSION` and exit |
| `-h`, `--help` | | | Print the usage and exit |

One run makes one request to the position source and, with `--routes`, at most that many
requests to the route source. Nothing is cached, saved or retried.

## Text output

One line per aircraft on standard output, seven TAB-separated fields:

| Field | Content |
| --- | --- |
| 1 | Callsign, or the 24-bit address when there is no usable callsign |
| 2 | Distance in kilometres, one decimal |
| 3 | Compass point and bearing in degrees from the point to the aircraft, for example `NW 314` |
| 4 | Barometric altitude in feet, `ground`, or `-` |
| 5 | Ground speed in knots, or `-` |
| 6 | Aircraft type designator, or `-` |
| 7 | Listed route as `FROM-TO` airport codes, or `-` |

Errors go to standard error, one per line, as `air-sweep: MESSAGE`.

## Result format

`--json` prints one object, format `air-scan/1`, on standard output. It is printed whenever the
arguments are valid: with aircraft, with none, and on an error.

| Key | Content |
| --- | --- |
| `format` | `air-scan/1` |
| `tool` | `name` (`air-sweep`) and `version` |
| `target` | `lat`, `lon` and `radius_km` as asked, and `airborne_only`, true with `--airborne` |
| `source` | The position source, `adsb.lol` |
| `observed_at` | The source's own time for its answer, UTC, or null if it gave none |
| `exit` | The exit status: 0, 1 or 2 |
| `in_range` | How many aircraft are inside the radius, before `--limit`; with `--airborne`, how many of them are in the air |
| `aircraft` | The nearest `--limit` aircraft, nearest first |
| `errors` | One object with a `message` per source that could not be read |

`exit` is 2 exactly when `errors` is not empty; otherwise it is 0 when `aircraft` is not empty
and 1 when it is.

Each aircraft has every key below. A value the source did not give, or gave in a shape the
field does not allow, is null.

| Key | Content |
| --- | --- |
| `hex` | 24-bit address, six lowercase hexadecimal digits; the source puts a `~` in front of an address that is not an ICAO one |
| `callsign` | Up to eight capital letters and digits |
| `registration` | Up to ten capital letters, digits and hyphens |
| `type` | Type designator, up to four capital letters and digits |
| `lat`, `lon` | Position, five decimals |
| `distance_km` | Great-circle distance from the point, one decimal |
| `bearing_deg` | Direction from the point to the aircraft, whole degrees from true north, 0 to 359 |
| `altitude_ft` | Barometric altitude in whole feet; null on the ground |
| `on_ground` | true when the source reports the aircraft on the ground |
| `speed_kt` | Ground speed in whole knots |
| `track_deg` | Direction of travel over the ground, whole degrees from true north, 0 to 359 |
| `vertical_rate_fpm` | Barometric rate of climb, feet per minute; negative in descent |
| `squawk` | Transponder code, four digits 0 to 7 |
| `emergency` | `general`, `lifeguard`, `minfuel`, `nordo`, `unlawful`, `downed` or `reserved` when the aircraft declares one |
| `position_age_s` | Seconds since the source last heard the position, one decimal |
| `route` | null, or with `--routes` the route the route source lists for the callsign |

A route has `airline` (a name, or null) and `from` and `to`, each with `iata`, `icao` and
`name`. Names are free text from the route source, with control characters removed and at most
80 characters.

Example, from the made-up data the tests use, with `--limit 2 --routes 1`:

```json
{
  "format": "air-scan/1",
  "tool": {
    "name": "air-sweep",
    "version": "0.1.1"
  },
  "target": {
    "lat": 51.47,
    "lon": -0.45,
    "radius_km": 15.0,
    "airborne_only": false
  },
  "source": "adsb.lol",
  "observed_at": "2026-01-01T12:00:00Z",
  "exit": 0,
  "in_range": 4,
  "aircraft": [
    {
      "hex": "4ca002",
      "callsign": null,
      "registration": "EI-TSA",
      "type": "A21N",
      "lat": 51.471,
      "lon": -0.452,
      "distance_km": 0.2,
      "bearing_deg": 309,
      "altitude_ft": null,
      "on_ground": true,
      "speed_kt": 3,
      "track_deg": null,
      "vertical_rate_fpm": null,
      "squawk": null,
      "emergency": null,
      "position_age_s": 0.0,
      "route": null
    },
    {
      "hex": "4ca001",
      "callsign": "TST101",
      "registration": "EI-TST",
      "type": "A320",
      "lat": 51.5,
      "lon": -0.5,
      "distance_km": 4.8,
      "bearing_deg": 314,
      "altitude_ft": 5200,
      "on_ground": false,
      "speed_kt": 240,
      "track_deg": 271,
      "vertical_rate_fpm": -832,
      "squawk": "4721",
      "emergency": null,
      "position_age_s": 0.4,
      "route": {
        "airline": "Test Air",
        "from": {
          "iata": "AAA",
          "icao": "TAAA",
          "name": "Alpha Field Runway"
        },
        "to": {
          "iata": "BBB",
          "icao": "TBBB",
          "name": "Bravo International"
        }
      }
    }
  ],
  "errors": []
}
```

## air-sweep mcp

Serves the sweep as a Model Context Protocol server over standard input and output, one
JSON-RPC 2.0 message per line, until standard input ends. It answers `initialize`, `ping`,
`tools/list` and `tools/call`. A line that is not JSON in UTF-8, or is nested too deeply to read,
gets a parse error (`-32700`), and the server goes on to the next line.

It has one tool, `air_sweep`:

| Argument | Required | Allowed | Default |
| --- | --- | --- | --- |
| `lat` | yes | number, -90 to 90 | |
| `lon` | yes | number, -180 to 180 | |
| `radius_km` | no | number, 1 to 250 | 15 |
| `limit` | no | whole number, 1 to 500 | 20 |
| `routes` | no | whole number, 0 to 20 | 0 |
| `airborne` | no | true or false | false |

The result carries the `air-scan/1` object unchanged, in `structuredContent` and as JSON text
in `content`. `isError` is true when the object's `exit` is 2. Arguments that cannot be used,
including any argument not in the table, are answered with `isError` true and a message, and no
source is asked.

## Exit status

| Status | Meaning |
| --- | --- |
| 0 | Aircraft are listed |
| 1 | The source listed no aircraft inside the radius |
| 2 | A source could not be read, or the arguments are not valid |

With invalid arguments the usage is printed on standard error and no object is printed.

## Errors

| Message | Cause |
| --- | --- |
| `HOST answered HTTP CODE` | The source answered with an error, or with a redirect, which is refused |
| `HOST answered HTTP 429; retry after N seconds` | The source's request allowance is used up, and it said when it ends |
| `cannot read HOST: REASON` | No connection, a timeout, or a connection that broke off |
| `HOST did not answer with JSON` | The answer is not a JSON document in UTF-8, or is nested too deep to read |
| `HOST answered with more than 16777216 bytes` | The answer is larger than any real one |
| `adsb.lol did not answer with an aircraft list` | The answer is JSON but not a list of aircraft |
| `routes not looked up: ...` | The route source failed; the aircraft are still listed, and no further route is asked for |
