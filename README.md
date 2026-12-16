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

The React/Vite website lives in `web/` and is deployed to Cloudflare Pages by [site.yml](.github/workflows/site.yml) after changes are pushed to `main`. The GitHub repository can stay private while the Pages site is public:

<https://game-doctor-site.pages.dev/>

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

The website can serve installer downloads without publishing the source repository or creating a public GitHub Release. The tagged-build workflow publishes only the installer files and a checksum manifest to a public Cloudflare R2 download bucket. Keep the GitHub repository and any GitHub Releases private; the installer binaries themselves must be anonymously downloadable for a no-login, one-click install flow.

### One-time Cloudflare setup

1. Create an R2 bucket, for example `game-doctor-downloads`.
2. Connect a download subdomain such as `downloads.example.com` to that bucket. Enable public read access for this bucket/domain. This exposes only the files uploaded there—not your source or GitHub Releases. Use a domain you control.
3. In Cloudflare Pages, create a **Direct Upload** project named `game-doctor-site` with production branch `main`. The GitHub Actions workflow deploys the built site to it. Add a custom domain to Pages when ready; the default URL is `https://game-doctor-site.pages.dev`.
4. Configure bucket CORS to allow `GET` and `HEAD` from the website origin (`https://game-doctor-site.pages.dev` and, if used, your custom site domain). The website fetches a JSON manifest from the download domain; the binary links themselves are ordinary browser downloads.
5. Create an R2 API token restricted to object read/write for this bucket. Do not put these credentials in the website or its JavaScript. Create a separate Cloudflare API token with Cloudflare Pages edit permission for this account.
6. In GitHub repository **Settings → Secrets and variables → Actions**, add variables:
   - `R2_ACCOUNT_ID` — Cloudflare account ID.
   - `R2_BUCKET` — bucket name.
   - `DOWNLOAD_BASE_URL` — public origin, e.g. `https://downloads.example.com` (no trailing slash).
   - `DOWNLOAD_MANIFEST_URL` — `https://downloads.example.com/releases/latest.json`.
   - `CF_ACCOUNT_ID` — Cloudflare account ID.
   - `CF_PAGES_PROJECT` — Pages project name, e.g. `game-doctor-site`.
7. Add Actions secrets `R2_ACCESS_KEY_ID` and `R2_SECRET_ACCESS_KEY` from the R2 token, plus `CLOUDFLARE_API_TOKEN` for Pages deploys.
8. After the website is merged to `main`, the workflow builds the public manifest URL into the site and deploys it to Cloudflare Pages.

The matching CORS rule is in [cloudflare-r2-cors.json](infra/cloudflare-r2-cors.json). For local site previews, copy [web/.env.example](web/.env.example) to `web/.env.local` and set your public manifest URL. `DOWNLOAD_BASE_URL` and `DOWNLOAD_MANIFEST_URL` are public URLs, not credentials; only the R2 access keys are secrets.

Push a version tag such as `v0.1.0`. Actions builds the Windows setup executable and Intel/Apple-silicon macOS installers, then uploads versioned assets and `releases/latest.json` to R2. The website checks that manifest and its platform buttons link directly to the installer. Missing assets are shown as unavailable rather than sending visitors to private GitHub Releases. The same manifest publishes SHA-256 checksums.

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
├── infra/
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
