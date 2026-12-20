# ΦVitaNova · Operation Living Genesis

PHI369 Labs · Repository 369 · MIT

Nine local research stations: eight deterministic, dimensionless simulation models and a fixed scientific-integrity audit. Synthetic plots and verifiable receipts do not establish clinical efficacy, safety, treatment recommendations, device operating settings, patient identity, or real-world permission.

## Run on Windows

Requires Python 3.11+ and Node.js 22.12+ with npm. From PowerShell in a clone:

```powershell
npm --prefix studio ci --ignore-scripts --no-audit --no-fund
npm --prefix studio test
npm --prefix studio run build
py -3 -m unittest discover -s tests -v
py -3 -m phivitanova.observatory
```

Open http://127.0.0.1:8765/ in your browser. No account, external runtime services, model downloads or paid dependencies. Node fetches the public locked development packages only during setup. The app binds to IPv4 loopback, and defaults to a research-only journal under your user profile. Specify an isolated file with --journal and a separate loopback port with --port. Stop with Ctrl+C. On Linux substitute python3 for py -3.

## Review

- [Constitution](docs/constitution.md), [architecture](docs/architecture.md), [verification plan](docs/verification.md)
- [Digital twin and replay](docs/r08.md), [ethics and formal checks](docs/r09.md), [Observatory UI](docs/observatory-ui.md)
- [Synthetic acceptance results](docs/acceptance-results.md), [candidate verification](docs/candidate-verification.md), and [rung receipts](docs/rung-receipts.md)
- [Local-preview integration profiles](spec/integration-preview-v1.json)

Local accounts and the filesystem are trusted. No external infrastructure or cross-repository integration is configured.

To independently audit an exported result without modifying it or the journal, run
`py -3 -m phivitanova.replay C:\path\to\export.json`. The same configuration and compatible
runtime should reproduce the exact result digest. A mismatch is reported, never accepted
as verification; model comparisons on another floating-point runtime may need numerical
comparison rather than byte equivalence.
