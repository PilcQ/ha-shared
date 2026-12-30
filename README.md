# ha-shared

[![Tests](https://github.com/PilcQ/ha-shared/actions/workflows/tests.yml/badge.svg)](https://github.com/PilcQ/ha-shared/actions/workflows/tests.yml)
[![License](https://img.shields.io/github/license/PilcQ/ha-shared)](LICENSE)

Shared checks for PilcQ Home Assistant integrations. One copy here, used by every repository.

## Event loop guard

Home Assistant must not decode or parse responses in its event loop. The guard reads `custom_components/**/*.py` and fails
when an `async` function calls `.decode()`, `response.json()`, `response.text()`, `json.loads` or an XML, HTML, CSV or PDF
parser directly.

Add it as a step in the test job, after Python is set up:

```yaml
      - uses: PilcQ/ha-shared/guard@main
```

Run it locally from an integration repository: `python path/to/ha-shared/guard/check.py .`

Allow a harmless call with a comment on the same line: `# loop-ok: <reason>`.

The guard does not follow calls into ordinary functions. Keep the runtime parser guard in `conftest.py`.

A change on `main` takes effect in every repository at its next test run.

## Support

Report problems in [issues](https://github.com/PilcQ/ha-shared/issues).

[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-pilcq-FFDD00?logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/pilcq)
