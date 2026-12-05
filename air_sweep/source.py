# SPDX-License-Identifier: Apache-2.0
"""The two public sources air-sweep reads: aircraft positions and callsign routes.

Each sweep makes one positions request and at most one route request per looked-up callsign.
Requests carry no key, no cookie and no detail about the caller beyond the coordinates asked
for. A redirect is refused, so an answer only ever comes from the host that was asked.
"""
import http.client
import json
import math
import urllib.error
import urllib.parse
import urllib.request

from . import __version__

POSITIONS = "https://api.adsb.lol"
ROUTES = "https://api.adsbdb.com"
KM_PER_NM = 1.852
MAX_BYTES = 16 * 1024 * 1024


class SourceError(Exception):
    """A source that could not be read, or whose answer is not what it should be."""


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class Source(object):
    """Reads positions and routes over HTTP; TIMEOUT is seconds per request."""

    def __init__(self, positions=POSITIONS, routes=ROUTES, timeout=15.0, name="adsb.lol"):
        self.positions_url, self.routes_url, self.timeout = positions, routes, timeout
        self.positions_name = name
        self._opener = urllib.request.build_opener(_NoRedirect)

    def positions(self, lat, lon, radius_km):
        """The source's answer for the aircraft around LAT, LON.

        The source takes whole nautical miles, so the radius is rounded up and the caller
        keeps only what is inside the radius asked for.
        """
        miles = max(1, min(250, int(math.ceil(radius_km / KM_PER_NM))))
        answer = self._get("%s/v2/point/%.4f/%.4f/%d" % (self.positions_url, lat, lon, miles))
        if answer is None:
            raise SourceError("%s answered HTTP 404" % self.positions_name)
        return answer

    def route(self, callsign):
        """The route database's answer for CALLSIGN, or None if it does not know it."""
        return self._get("%s/v0/callsign/%s" % (self.routes_url, urllib.parse.quote(callsign)))

    def _get(self, url):
        """The JSON document at URL, None on HTTP 404, or a SourceError."""
        host = urllib.parse.urlsplit(url).hostname
        request = urllib.request.Request(url, headers={
            "User-Agent": "air-sweep/%s" % __version__, "Accept": "application/json"})
        try:
            with self._opener.open(request, timeout=self.timeout) as response:
                body = response.read(MAX_BYTES + 1)
        except urllib.error.HTTPError as exc:
            wait = (exc.headers.get("Retry-After") or "").strip()
            exc.close()
            if exc.code == 404:
                return None
            if exc.code == 429 and wait.isdigit() and len(wait) <= 6:
                raise SourceError("%s answered HTTP 429; retry after %d seconds"
                                  % (host, int(wait)))
            raise SourceError("%s answered HTTP %d" % (host, exc.code))
        except (urllib.error.URLError, http.client.HTTPException, OSError) as exc:
            raise SourceError("cannot read %s: %s" % (host, getattr(exc, "reason", None) or exc))
        if len(body) > MAX_BYTES:
            raise SourceError("%s answered with more than %d bytes" % (host, MAX_BYTES))
        try:
            return json.loads(body.decode("utf-8"))
        except (ValueError, RecursionError):
            raise SourceError("%s did not answer with JSON" % host)
