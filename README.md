# Game Doctor

A small desktop diagnostic tool for checking whether game lag appears to start on the home network, beyond the router, or at the game server. It also records local PC health alongside ping samples.

## Features

- **Lag timeline:** network latency only, shown as a connected, rolling five-minute graph.
- **PC Health:** CPU, memory, disk-space, and (where supported) GPU utilization with basic resource advice.
- **Combined view:** timestamped network and PC-health measurements in one table, with CSV export. It does not duplicate the graphs. Samples are retained in memory for up to 24 hours; the table shows the latest 500 records and the CSV includes all retained records.
- **Optional game server ping:** enter a game server IP/hostname, not the game's website.

The app checks your router, `1.1.1.1`, and `8.8.8.8`. It does not send telemetry. Evidence is written only when you choose a CSV export location. GPU utilization currently uses `nvidia-smi`; Apple, Intel, and AMD GPU utilization may show as unavailable.

## Requirements

- Python 3.10 or later
- Tk support in the Python installation
- `psutil` (installed automatically below)

## Run from source

```sh
python -m pip install .
python gui.py
```

The GUI can also be started using the installed `game-doctor` command. The command-line monitor remains available as `python lag_doctor.py` or `lag-doctor` after installation.

## Tests and lint

```sh
python -m pip install -e ".[dev]"
python -m unittest discover -s tests -v
ruff check .
```

## Windows tester build

The GitHub Actions workflow builds a standalone Windows executable when a version tag such as `v0.1.0` is pushed. It publishes the executable as a GitHub Release asset. Tester download page:

<https://github.com/yousefsandoqa/Game-Doctor/releases/latest>

The executable is currently unsigned, so Windows SmartScreen may show a warning. A release only appears after the workflow is run from a version tag and completes successfully.
For testers who are not repository collaborators, the repository must be public for this link to work without signing in.

## Why there is no Dockerfile

This is a native Tk desktop app that needs a display and access to the host's network/ping utilities. A container would require platform-specific GUI forwarding and host-network permissions, making it a poor MVP tester download. The Windows executable is the supported tester artifact; source installation remains available on macOS and Linux.

## Project layout

```text
.
├── .github/
│   ├── CODEOWNERS
│   └── workflows/
├── tests/
├── LICENSE
├── gui.py
├── lag_doctor.py
├── pyproject.toml
├── requirements.txt
└── README.md
```

## License

MIT. See [LICENSE](LICENSE).
