# Security

`air-sweep` makes HTTPS requests to two fixed hosts, `api.adsb.lol` and `api.adsbdb.com`, and
does nothing else: it reads no file, writes no file and runs no other program. It refuses
redirects, limits the size of an answer, and keeps a field from a source only if it has the
shape that field allows. See [Limitations and security](docs/limitations-and-security.md).

## Reporting a vulnerability

Please report security problems privately, through GitHub's "Report a vulnerability" button on the
repository's Security tab. Please do not open a public issue. You can expect a reply within a week.
