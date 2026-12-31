# Security

- API keys are read from the environment or a local `.env`, which git ignores.
- Use keys with futures trading only: **no withdrawal permission**, restricted to your IP.
- The dashboard is read-only and binds to localhost. It has no login; do not expose it.
- Testnet is the default for anything that signs a request. Real money needs `--mode live`
  and every condition in `neptune/live/gate.py`.

Report a vulnerability through a private GitHub security advisory on this repository.
