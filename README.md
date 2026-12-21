# eApps — EoS App Catalog and Multi-Platform App Monorepo

<!-- begin: org-uniform badges (audit-2026-05) -->
[![CI](https://github.com/embeddedos-org/eApps/actions/workflows/ci.yml/badge.svg)](https://github.com/embeddedos-org/eApps/actions/workflows/ci.yml)
[![CodeQL](https://github.com/embeddedos-org/eApps/actions/workflows/codeql.yml/badge.svg)](https://github.com/embeddedos-org/eApps/actions/workflows/codeql.yml)
[![OpenSSF Scorecard](https://api.securityscorecards.dev/projects/github.com/embeddedos-org/eApps/badge)](https://securityscorecards.dev/viewer/?uri=github.com/embeddedos-org/eApps)
[![Release](https://img.shields.io/github/v/tag/embeddedos-org/eApps?label=release&sort=semver)](https://github.com/embeddedos-org/eApps/releases)
[![License](https://img.shields.io/github/license/embeddedos-org/eApps)](LICENSE)
<!-- end: org-uniform badges (audit-2026-05) -->
[![Book](https://github.com/embeddedos-org/eApps/actions/workflows/book-build.yml/badge.svg)](https://github.com/embeddedos-org/eApps/actions/workflows/book-build.yml)

eApps holds the EoS application catalog (`data/apps.json`), the static storefront
that displays it, a suite of C/LVGL apps for EoS and desktop targets, and per-platform
app folders (mobile, web, browser extension, IDE, CLI, enterprise).

Storefront (GitHub Pages): [embeddedos-org.github.io/eApps](https://embeddedos-org.github.io/eApps/)

---

## Status

**Experimental.** The catalog, its validator and the storefront work locally. The
native CMake build and its C unit tests run in CI (`ci.yml`). Most per-app folders are
still scaffolds. A few apps contain real
logic, and many folders are a shared template with the app's name filled in. The table
below shows the state of each area as it is in this repository today.

| Area | Folder | What is there | Maturity |
|---|---|---|---|
| Catalog + storefront | `data/`, `index.html`, `js/`, `css/`, `schemas/`, `scripts/` | `apps.json` (124 entries, 12 categories), JSON schema, validator, generator, static storefront | Working; validator runs in CI. Some `meta` fields in `apps.json` (such as `total_tests`) are hand-set and not current |
| Native C/LVGL apps | `apps/`, `core/`, `port/`, `cmake/` | 46 app folders, all wired into CMake, plus shared core libraries and display/input ports for SDL2, Android, iOS, TV, Web and EoS | Mixed (see below) |
| Mobile (Flutter) | `mobile-apps/` | 36 Flutter projects | `eserviceapps`, `etrack`, `eride`, `ewallet`, `esocial`, `emaps`, `etravel` have app code; the other 29 are a 43-line starter `main.dart` |
| Web apps | `web-apps/` | 33 apps, each an `index.html` with a web app `manifest.json` | Games and a few utilities have their own logic; 18 share one template. No service workers yet, so they do not work offline |
| Browser extensions | `browser-extensions/` | 20 Manifest V3 extensions | Scaffolds: manifest, icons and a popup page. The `popup/popup.js` and `background.js` files the manifests and popups refer to are not in the repo |
| IDE extensions | `dev-tools/` | 14 tools, each a VS Code extension stub and a JetBrains `plugin.xml` | Scaffolds (the VS Code entry point shows one message) |
| CLI tools | `cli-tools/` | 22 tools: 14 Python (`click`) and 8 Node.js | Scaffolds: Python tools have only a `status` command; Node tools have a `package.json` but no entry script |
| Enterprise | `enterprise/` | 12 deployment templates (Dockerfile, docker-compose, Helm `Chart.yaml` and `values.yaml` with no chart templates, deployment guide) | Templates only; the server code they refer to is not in this repo |
| Desktop | `desktop-apps/` | `edb` (Python database, about 5,000 lines, own tests), `ebrowser` (C skeleton), `eoffice` (package manifests and build config, no app source) | `edb` has working code; the other two are placeholders |
| Office/editor integrations | `extensions/` | 10 folders (browser, safari, vscode, jetbrains, obsidian, slack, raycast, github, google-workspace, office365) with manifests and build scripts | Scaffolds |

### Native apps in detail

All 46 folders under `apps/` are wired into CMake. Only three have substantial code:

- **eWiFi**: Wi-Fi manager, with a credential vault and shell-argument hardening (unit tested)
- **eRemote**: universal remote engine, IR/BLE/Wi-Fi model (unit tested; see [apps/eremote/README.md](apps/eremote/README.md))
- **eBot**: HTTP client for an EAI eBot server (`/v1/chat`, `/v1/complete`, `/v1/status`, `/v1/models`), unit tested against a loopback server

Ten more have a small screen with some logic (roughly 60 to 130 lines of C each):

- **eGuard**: start/stop toggle, interval picker and elapsed-time counter. Its description says it prevents sleep, lock and idle, but the code does not call any OS API to do that yet
- Snake, Tetris, Minesweeper, Dice, eClock, eTimer, eCal, eNote, eTrack: minimal versions (for example a dice roll with history, a countdown timer, a word counter, a fixed month view in eCal, sample shipments in eTrack). Snake and Tetris run a tick timer but do not read input yet, and Minesweeper places mines and lays out the grid but does not handle clicks

The other 33 folders, including the `suite` launcher, `ehmi` and `esettings`, are
placeholder screens. Each registers app metadata and a lifecycle, and shows a title,
a status line and a button.

---

## Where it fits in EoS

eApps belongs to the domain-and-products tier of EoS (application layer). It is the
application catalog and marketplace front end. Platform and service layers do not
depend on it, and it is not on the critical path of the core platform. Apps are meant
to run with per-app permissions and signing, not as init or daemon subsystems.

---

## Quick start

### Validate the catalog and run the Python tests

These need only Python 3 and the standard library.

```bash
python3 scripts/validate_apps.py data/apps.json
python3 -m unittest discover -s tests -p "test_app_metadata.py"
python3 -m unittest discover -s tests -p "test_generate_apps_total.py"
```

The web app regression tests need `pytest` and Node.js, as in CI:

```bash
python3 -m pytest tests/test_econverter_web.py tests/test_snake_web.py tests/test_minesweeper_web.py -v
```

### Run the storefront locally

```bash
python3 -m http.server 8000      # then open http://localhost:8000/
```

The page loads `data/apps.json` with `fetch`, so it must be served over HTTP. Opening
it as a `file://` URL does not work.

### Build the native apps (C/LVGL)

You need CMake 3.14 or newer, a C11 compiler and SDL2 (`libsdl2-dev` on Debian/Ubuntu,
`brew install sdl2` on macOS). The `extern/lvgl` submodule is not checked in, so CMake
downloads LVGL with `FetchContent` at configure time. This step needs network access.

```bash
cmake -B build -DBUILD_TESTING=ON
cmake --build build --parallel
ctest --test-dir build --output-on-failure
```

Category options (all `ON` by default): `EAPPS_BUILD_PRODUCTIVITY`, `EAPPS_BUILD_MEDIA`,
`EAPPS_BUILD_GAMES`, `EAPPS_BUILD_CONNECTIVITY`, `EAPPS_BUILD_SECURITY`,
`EAPPS_BUILD_WEB`, `EAPPS_BUILD_SUITE`. Cross-compile toolchain files are in `cmake/`
(Linux, Windows, Android, Android TV, iOS, Emscripten, EoS). CPack settings for NSIS,
DMG, DEB and RPM installers are in the top-level `CMakeLists.txt`.

### Flutter apps

```bash
cd mobile-apps/eserviceapps && flutter pub get && flutter test
```

---

## Tests

| Suite | Command | Notes |
|---|---|---|
| Catalog validator + unit tests | see Quick start | Run in CI (`ci.yml`) |
| Web app regressions | `pytest tests/test_*_web.py` | Run in CI; needs Node.js |
| Native C unit tests | `ctest --test-dir build` | `tests/CMakeLists.txt`: expression parser, math/string/date utils, registry, game engine, prefs, app lifecycle, eRemote, eWiFi, eBot |
| Everything above, in one run | `python3 run_all_tests.py` | Runs `pytest tests` (including `tests/functional`, `tests/performance`, `tests/simulation`) with the current interpreter, then configures `build-run-all-tests/` with `BUILD_TESTING=ON`, builds and runs `ctest`. Prints PASS / FAIL / NOT RUN per suite; exits 0 only if both ran and passed, 1 on any failure, 2 if nothing failed but a suite could not run (no pytest, no cmake, or `--skip-cmake`). `--cmake-arg=...` passes extra configure arguments. Currently exits 1: the structure and merge-validation checks below report failures |
| Structure checks | `pytest tests/test_web_apps.py tests/test_browser_extensions.py tests/test_native_apps.py` | Currently report failures for the missing service workers, popup scripts and some native app metadata |
| Merge validation | `python3 -m unittest tests/test_merge_validation.py` | **Out of date.** It still expects the EoStudio and EoSim sources and parts of eOffice, eBrowser and eServiceApps, which have moved to their own repositories, so 34 of its 94 checks fail or error |

---

## How catalog delivery is set up

```
data/apps.json  ──read by──>  index.html + js/marketplace.js  ──deployed to──>  GitHub Pages
      ▲
      └── updated by release workflows when an app tag is pushed
```

GitHub Actions workflows in `.github/workflows/` build and release each category when a
matching tag is pushed. Each workflow defines its exact steps, required secrets and
outputs. Some of these pipelines package folders that are still scaffolds (see Status).

| Workflow | Trigger |
|---|---|
| `ci.yml` | Push / PR to `master`: catalog validation, web app tests, native build and `ctest` on Linux/macOS/Windows, per-category builds, sanitizers, JS lanes |
| `deploy-marketplace.yml` | Push to `master` touching `index.html`, `css/`, `js/`, `data/` |
| `deploy-pages.yml` | Push to `master` touching `docs/site/` |
| `build-browser-extensions.yml` | Tags `eoffice-chrome-v*`, `eoffice-firefox-v*`, `eoffice-safari-v*`, `eos-ext-*-v*` |
| `build-vscode-extension.yml` | Tag `eoffice-vscode-v*` |
| `build-mobile.yml` | Tags `eride-v*`, `esocial-v*`, `etrack-v*`, `etravel-v*`, `ewallet-v*` |
| `build-desktop.yml` | Tags `eoffice-desktop-v*`, `eostudio-v*`, `eosim-v*`, `ebrowser-v*` |
| `build-cli-tools.yml` / `build-enterprise.yml` | Tags `eos-cli-v*`, `eos-*-cli-v*` / `enterprise-*-v*` |
| `release-app.yml` | Any `*-v*` tag: GitHub Release and `apps.json` update |
| `release.yml`, `release-suite.yml` | `vX.Y.Z` tags |

Other workflows cover CodeQL, OpenSSF Scorecard, nightly/weekly jobs, simulation and
mobile tests, the book PDF and the promo video. `ci-native.yml` only triggers on
pushes to `main`, but the default branch is `master`, so `ci.yml` is the workflow that
actually runs the native build.

---

## Repository layout

```
eApps/
├── index.html, css/, js/       Storefront (reads data/apps.json)
├── data/                       apps.json catalog, platform-matrix.json
├── schemas/                    app-metadata JSON schema, AI-capability registry
├── scripts/                    validate_apps.py, generate_apps_json.py, packaging helpers
├── updates/                    Chrome/Firefox auto-update manifests
├── apps/                       46 native C/LVGL apps (incl. suite launcher)
├── core/                       Shared C libraries: common, ui, storage, network, platform
├── port/                       LVGL display/input ports: sdl2, android, ios, tv, web, eos
├── cmake/                      Toolchain files
├── extern/                     lv_conf.h and LVGL header shim
├── tests/                      C unit tests and Python test suites
├── mobile-apps/                36 Flutter projects
├── service-apps/               Small Flutter + Firebase configuration project
├── web-apps/                   33 web apps
├── browser-extensions/         20 Manifest V3 extensions
├── dev-tools/                  14 VS Code / JetBrains extension stubs
├── cli-tools/                  22 CLI tool stubs (Python, Node.js)
├── enterprise/                 12 Docker / Helm deployment templates
├── desktop-apps/               edb, ebrowser, eoffice
├── extensions/                 10 office/editor integration scaffolds
├── shared/js/                  Shared JS helpers (api.js, auth.js, utils.js)
├── installer/                  Linux .desktop file, macOS Info.plist template
├── dist/                       Prebuilt eOffice Firefox .xpi and VS Code .vsix, image READMEs
├── docs/                       Guides, book, wiki pages, product page
└── .github/workflows/          CI/CD
```

---

## Related repositories

Several products that started in or were merged into this repository now live on their
own:

| Product | Repository |
|---|---|
| eOffice | [embeddedos-org/eOffice](https://github.com/embeddedos-org/eOffice) |
| EoStudio | [embeddedos-org/EoStudio](https://github.com/embeddedos-org/EoStudio) |
| EoSim | [embeddedos-org/EoSim](https://github.com/embeddedos-org/EoSim) |
| eBrowser | [embeddedos-org/eBrowser](https://github.com/embeddedos-org/eBrowser) |
| eServiceApps | [embeddedos-org/eServiceApps](https://github.com/embeddedos-org/eServiceApps) (merged into `mobile-apps/eserviceapps/`) |

`desktop-apps/ebrowser/` and `desktop-apps/eoffice/` are leftovers from those merges.
The maintained code is in the standalone repositories.

---

## Documentation

- [docs/marketplace-architecture.md](docs/marketplace-architecture.md): storefront and catalog architecture
- [docs/architecture.md](docs/architecture.md): native app architecture
- [docs/adding-apps.md](docs/adding-apps.md): add a new native app and catalog entry
- [docs/platform-guide.md](docs/platform-guide.md): platform-specific build notes
- [docs/porting-guide.md](docs/porting-guide.md): port native apps to a new platform
- [docs/ai-capability-permissions.md](docs/ai-capability-permissions.md): AI capability permission model
- [docs/wasm-app-model-study.md](docs/wasm-app-model-study.md), [docs/wasm-runtime-integration.md](docs/wasm-runtime-integration.md): WASM app model notes
- [docs/wiki/](docs/wiki/), [docs/book/](docs/book/): wiki pages and book source
- [CHANGELOG.md](CHANGELOG.md)

---

## Security

Do not open public issues for vulnerabilities. Follow [SECURITY.md](SECURITY.md): email
security@embeddedos.org or use GitHub private security advisories.

- Signing keys and tokens for release workflows come from GitHub Actions secrets, not
  from files in the repository.
- `desktop-apps/edb` reads its default admin password from `EDB_ADMIN_PASSWORD`. If
  that variable is unset, it generates a random password and writes it to the log.
- Most apps here are scaffolds and have not had a security review. Do not deploy them
  in production.

---

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) and [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).

1. Fork the repository and create a feature branch.
2. Make changes in the right category folder.
3. If you add or change an app listing, update `data/apps.json` and run
   `python3 scripts/validate_apps.py data/apps.json`.
4. Run the tests that apply (see [Tests](#tests)).
5. Open a pull request against `master`.

---

## License

[MIT](LICENSE). Copyright (c) 2024-2026 EmbeddedOS (EoS) Research Foundation. See also
[NOTICE](NOTICE).

<!-- begin: release-model (audit-2026-05) -->
## Release model

`master` is the line of development; every PR lands here. `release` is a
rolling pointer to the latest released `vX.Y.Z` tag, updated automatically
by [`.github/workflows/sync-release-branch.yml`](.github/workflows/sync-release-branch.yml).
Tags are immutable.

See [embeddedos-org/.github/STANDARDS.md](https://github.com/embeddedos-org/.github/blob/master/STANDARDS.md)
for the org-wide tag scheme and release model.
<!-- end: release-model (audit-2026-05) -->
