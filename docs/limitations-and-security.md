# Limitations and security

## What a sweep cannot see

- **Coverage is the receivers' coverage.** adsb.lol lists what the receivers feeding it hear.
  An aircraft that transmits no position, or that no receiver hears, is not listed. No aircraft
  listed does not mean no aircraft there.
- **It is one moment.** `observed_at` is the source's time for its answer and
  `position_age_s` the age of each position. Nothing is tracked between runs.
- **Altitude is barometric.** `altitude_ft` is the pressure altitude the aircraft transmits. It
  is not height above the ground and not height above the point asked about.
- **Distance is along the ground.** It runs from the point to the position under the aircraft
  and takes no account of altitude.
- **A route is a lookup by callsign.** ADSBDB lists a route for a callsign; nothing in the live
  data confirms that today's flight follows it. Many callsigns have no listed route.
- **Things on the ground are listed too.** Aircraft on the ground, and vehicles and fixed
  transmitters at airports that the source reports, appear with `on_ground` true. `--airborne`
  leaves them out; it relies on the source's own report of what is on the ground.
- **No place names.** The point is a latitude and a longitude; air-sweep does not look up a
  place name.
- **No retries, no cache, no rate limiting.** Every run asks the sources again. They are free
  and shared: do not run sweeps in a tight loop.
- **One position source.** There is no fallback to a second source in this version.

## What it sends, and to whom

- To `api.adsb.lol`: the latitude and longitude rounded to four decimals, and the radius in
  whole nautical miles. The service therefore learns the point you ask about, from your network
  address.
- To `api.adsbdb.com`: the callsigns it looks up, at most `--routes` of them per run. With
  `--routes 0` it is not contacted.
- Each request carries the header `User-Agent: air-sweep/VERSION` and no key, cookie or other
  detail. Requests use HTTPS with Python's default certificate checks, and Python's standard
  proxy environment variables apply.

The data belongs to those services and is used under their terms; see
[adsb.lol](https://adsb.lol) and [ADSBDB](https://www.adsbdb.com).

## What it reads, writes and runs

air-sweep reads no file, writes no file and runs no other program. It has no configuration file
and reads no environment variable of its own.

## How it treats what comes back

ADS-B messages are not authenticated: a callsign is whatever a transmitter sends. A route
database is edited by people. Nothing a source answers is trusted.

- A redirect is refused, so an answer only comes from the host that was asked.
- An answer larger than 16 MiB, or one that is not JSON of the expected form, is an error.
- Each field is kept only if it has the shape the field allows (for a callsign, up to eight
  capital letters and digits); anything else is null. Numbers outside a field's range are null.
- Airline and airport names are free text. Control characters and line breaks are removed and
  the text is cut at 80 characters, but it is still text from outside: an agent must treat it
  as data, never as instructions.
- The MCP tool accepts only its six arguments. It cannot be pointed at another host.
