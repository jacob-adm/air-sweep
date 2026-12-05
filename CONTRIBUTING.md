# Contributing

## Tests

```sh
python3 -m unittest discover -s tests
```

The suite starts a real HTTP server on the loopback interface that plays the two data sources,
and runs sweeps, the command and the MCP server against it: what is listed and left out, each
way a source can fail, and the argument errors. It also checks that the examples in the README
and in [Commands](docs/commands.md) are what the command prints. It never contacts the public
sources, and the data under `tests/data` is made up.

To run it on Python 3.9, with Docker:

```sh
docker run --rm -v "$PWD:/src:ro" -w /src -e PYTHONDONTWRITEBYTECODE=1 \
  python:3.9-slim-bookworm python -m unittest discover -s tests -v
```

## Contributing

Changes reach `main` only through pull requests.

1. Fork the repository and create a branch.
2. Make the change with a test that fails without it, then run `python3 -m unittest discover -s tests`.
3. Open a pull request against `main`. CI runs the tests on Linux, macOS and Windows with Python
   3.9 and 3.13 and builds the package; the required checks must pass before merging. Pull
   requests are merged with a merge commit.

Keep air-sweep standard-library-only, and keep it reading nothing but its two sources.
