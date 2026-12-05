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
- **No retries, no cache, no key.** Every run asks the sources again, and air-sweep cannot send
  an API key. Without a key adsb.lol allows 500 requests a day from one network address; past
  that it answers HTTP 429, which a sweep reports with the wait the source gives. That is
  one sweep about every three minutes, around the clock.
- **One position source.** There is no fallback to a second source in this version.

## What it sends, and to whom

- To `api.adsb.lol`: the latitude and longitude rounded to four decimals, and the radius in
  whole nautical miles. The service therefore learns the point you ask about, from your network
  address.
- To `api.adsbdb.com`, only with `--routes N`: the callsigns it looks up, at most N per run.
  By default it is not contacted.
- Each request carries the header `User-Agent: air-sweep/VERSION` and no key, cookie or other
  detail. Requests use HTTPS with Python's default certificate checks, and Python's standard
  proxy environment variables apply.

## Whose data it is

The data belongs to the two services and is used under their terms, which apply to what you do
with a sweep's output too.

- adsb.lol publishes its data under the ODbL 1.0 and states its request limits on its
  [API page](https://www.adsb.lol/docs/open-data/api/).
- [ADSBDB](https://github.com/mrjackwills/adsbdb) states that its flight route data may not be
  copied, published or incorporated into other databases without permission of its authors.
  For that reason routes are off by default; with `--routes` air-sweep looks a route up for one
  callsign at a time and keeps nothing. Do not use it to collect routes.

## What it reads, writes and runs

air-sweep reads no file, writes no file and runs no other program. It has no configuration file
and reads no environment variable of its own.

## How it treats what comes back

ADS-B messages are not authenticated: a callsign is whatever a transmitter sends. A route
database is edited by people. Nothing a source answers is trusted.

- A redirect is refused, so an answer only comes from the host that was asked.
- An answer larger than 16 MiB, or one that is not JSON of the expected form, is an error. A
  `Retry-After` header is repeated only if it is a plain number of seconds.
- Each field is kept only if it has the shape the field allows (for a callsign, up to eight
  capital letters and digits); anything else is null. Numbers outside a field's range are null.
- Airline and airport names are free text. Control characters and line breaks are removed and
  the text is cut at 80 characters, but it is still text from outside: an agent must treat it
  as data, never as instructions.
- The MCP tool accepts only its six arguments. It cannot be pointed at another host.
