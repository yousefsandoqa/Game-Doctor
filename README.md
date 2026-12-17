# Game Doctor

A desktop performance companion for checking whether game lag starts on the home network, beyond the router, or at the game server. It records PC health beside ping samples. The companion website is a game-inspired product and download site; the app currently opens as a standalone desktop GUI, not an in-game overlay.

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

## Website

The React/Vite website lives in `web/`. [site.yml](.github/workflows/site.yml) builds it from this private source repo and publishes only the static website to the public distribution repo's `gh-pages` branch:

<https://yousefsandoqa.github.io/Game-Doctor-Distribution/>

The privacy policy is available in [privacy-policy.md](privacy-policy.md) and as the published web page at [web/public/privacy-policy.html](web/public/privacy-policy.html): <https://yousefsandoqa.github.io/Game-Doctor-Distribution/privacy-policy.html>. Use the public URL in the Microsoft Store listing.

The website's Windows download panel includes a Microsoft Store button. It is intentionally disabled while its placeholder product URL is configured in [.github/workflows/site.yml](.github/workflows/site.yml). After the Store listing is published, replace `REPLACE_WITH_STORE_PRODUCT_ID` with the Store product ID; the button will then link to the live listing while the direct installer remains available.

To work on it locally:

```sh
cd web
npm ci
npm run dev
```

Create a production build with `npm run build` from `web/`.

## Tests and lint

```sh
python -m pip install -e ".[dev]"
python -m unittest discover -s tests -v
ruff check .
```

## Desktop installers and tester downloads

You can keep this source repository private and use GitHub Free—no Cloudflare account or credit card is needed. A separate public repo contains the built website and public installer releases; it does not contain the Python app source. The release binaries are public so website visitors can download them without signing in.

### One-time GitHub setup

1. Create a **public** GitHub repo named `Game-Doctor-Distribution` and initialize it with a README. Keep this app/source repo private.
2. In the distribution repo, enable Pages from **Settings → Pages → Deploy from a branch**, selecting `gh-pages` and `/ (root)`. The default site URL is `https://yousefsandoqa.github.io/Game-Doctor-Distribution/`.
3. Create a fine-grained GitHub token restricted to `Game-Doctor-Distribution`, with **Contents: Read and write** permission.
4. In this private source repo, add the Actions secret `DISTRIBUTION_REPO_TOKEN` with the token from step 3. The distribution repo name is already configured in the workflows; no Actions variable is needed.
5. Merge the site and workflow changes to `main`. The site workflow publishes the generated website to `gh-pages`; the website checks the latest public release in the distribution repo and links directly to the matching installer asset.
6. Push a version tag such as `v0.1.0`. The release workflow builds Windows and both macOS installers, then publishes those installers plus `SHA256SUMS.txt` as a release in the distribution repo. It does not publish this private source repo.

The Windows release also includes `GameDoctor-MicrosoftStore-x64.msix` for Partner Center submission. Upload that package from the app's **Packages** page; it targets Windows Desktop x64 and uses the app identity reserved in Partner Center. The package is unsigned because Microsoft signs Store packages after certification. The workflow retains the existing Windows setup `.exe` for direct downloads. Store updates are not submitted automatically: upload a new package in a new Partner Center submission and complete certification for each release. Store package versions are mapped from `vMAJOR.MINOR.PATCH` to `1.(MAJOR × 1000 + MINOR).PATCH.0` to keep the Store-required first field nonzero and the fourth field zero.

The download buttons use GitHub's direct release asset URLs—no R2 bucket, manifest, or download server is involved. If the public release is missing, the UI reports that the installer is not published yet.

Installers are unsigned, so Windows SmartScreen or macOS Gatekeeper may show a warning. Code-signing certificates can be added later for a smoother consumer install experience.

## Why there is no Dockerfile

This is a native Tk desktop app that needs a display and access to the host's network/ping utilities. A container would require platform-specific GUI forwarding and host-network permissions, making it a poor MVP tester download. The Windows executable is the supported tester artifact; source installation remains available on macOS and Linux.

## Project layout

```text
.
├── .github/
│   ├── CODEOWNERS
│   └── workflows/
├── installer/
│   └── windows/
├── tests/
├── web/
│   ├── public/
│   └── src/
├── LICENSE
├── gui.py
├── lag_doctor.py
├── pyproject.toml
├── requirements.txt
└── README.md
```

## License

MIT. See [LICENSE](LICENSE).
