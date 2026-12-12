A saved DNS URI RDATA line needs valid numbers and a quoted target to be useful.

[![Checks](https://github.com/bde-labs/uri-rr-check/actions/workflows/checks.yml/badge.svg)](https://github.com/bde-labs/uri-rr-check/actions/workflows/checks.yml) ![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue) ![Zero dependencies](https://img.shields.io/badge/dependencies-zero-brightgreen) ![MIT](https://img.shields.io/badge/license-MIT-blue)

## Quickstart

```sh
uvx --from git+https://github.com/bde-labs/uri-rr-check uri-rr-check samples/clean.txt
pipx install git+https://github.com/bde-labs/uri-rr-check
uri-rr-check samples/clean.txt
python3 -B -m uri_rr_check samples/clean.txt
```

The clean sample prints:

```text
priority: 10
weight: 1
target: https://files.internal/public
```

## What it checks

The tool reads one UTF-8 line with optional `URI` type, priority and weight from 0 to 65535, and a quoted, nonempty target with an ASCII URI scheme and colon. It prints one error if the line fails a check.

## Scope and non-goals

The tool does not query DNS, does not open the URI, and does not read an owner name. It does not validate the text after the scheme colon or look up scheme registrations.

## Contributing

Issues, fixtures, and pull requests are welcome. Run `bash check` before submitting changes.
