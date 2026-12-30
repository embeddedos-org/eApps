# eApps: System overview

- Status: Proposed
- Last verified against: master at 0cb927e
- Organisation design: EoS v10.2.1 (`.github/docs/ecosystem/`)

## Purpose and scope

eApps holds the EoS application catalog and the applications listed in it. In scope at 0cb927e (36 subsystems, each described in [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md)):

- **Catalog lane**: [`data/apps.json`](../../data/apps.json) (124 entries in `apps`, `meta.total_apps` = 124, 12 categories), the JSON schema [`schemas/app-metadata.schema.json`](../../schemas/app-metadata.schema.json), the AI capability vocabulary [`schemas/ai-capabilities.registry.json`](../../schemas/ai-capabilities.registry.json), the validator [`scripts/validate_apps.py`](../../scripts/validate_apps.py), the generator [`scripts/generate_apps_json.py`](../../scripts/generate_apps_json.py) and release-URL rewriters in [`scripts/`](../../scripts).
- **Storefront**: [`index.html`](../../index.html), [`css/`](../../css), [`js/marketplace.js`](../../js/marketplace.js), [`assets/`](../../assets), [`icons/`](../../icons), published by [`.github/workflows/deploy-marketplace.yml`](../../.github/workflows/deploy-marketplace.yml).
- **Native application suite** (C11, LVGL): 46 folders under [`apps/`](../../apps), five core libraries under [`core/`](../../core), six ports under [`port/`](../../port), toolchain files under [`cmake/`](../../cmake) and LVGL configuration under [`extern/`](../../extern). Three apps hold substantial code (eWiFi 2362 C lines, eRemote 1106, eBot 674); the other folders are small screens ([`README.md`](../../README.md), "Native apps in detail", says the same).
- **Flutter lane**: 36 projects under [`mobile-apps/`](../../mobile-apps), of which the eServiceApps super-app ([`mobile-apps/eserviceapps/`](../../mobile-apps/eserviceapps), 6433 Dart lines) and six standalone service apps use Firebase Authentication, Cloud Firestore, Messaging and Storage (their shared `lib/core/` modules are imported but not tracked); [`service-apps/`](../../service-apps) holds Firebase project files and one-line Dart placeholders.
- **Other per-platform folders**: [`web-apps/`](../../web-apps) (33 progressive web apps), [`browser-extensions/`](../../browser-extensions) (20), [`dev-tools/`](../../dev-tools) (14), [`cli-tools/`](../../cli-tools) (22), [`enterprise/`](../../enterprise) (12 deployment templates), [`shared/js/`](../../shared/js). Folder counts were checked with `git ls-files`. Apart from the web apps these are scaffolds.
- **Copies of other repositories**: [`desktop-apps/`](../../desktop-apps) holds `edb` (74 files), `ebrowser` (87 files) and `eoffice` (20 files); [`extensions/`](../../extensions) holds ten eOffice integration folders (81 files) added by merge commit `6e8d178`.
- **Distribution files**: [`updates/`](../../updates) (extension auto-update manifests), [`dist/`](../../dist) (two eOffice packages and 13 image README placeholders), [`installer/`](../../installer).
- **Repository operations**: 31 workflow files in [`.github/workflows/`](../../.github/workflows), documentation in [`docs/`](../../docs), the promo video sources in [`promo/`](../../promo), and contributor and agent guidance ([`.ai/`](../../.ai), [`AGENTS.md`](../../AGENTS.md) and root guides).

## Out of scope

- Boot, init and device programming (organisation design: "Explicitly not owned: boot or init, unrestricted installation").
- Building or signing OS images. The catalog lists OS and simulator images (category `os-images`, 13 entries), but the matching files in [`dist/`](../../dist), for example [`dist/eos-liveusb-README.txt`](../../dist/eos-liveusb-README.txt), say "This is a placeholder release".
- Server code for the enterprise templates: [`enterprise/essh/docker/Dockerfile`](../../enterprise/essh/docker/Dockerfile) starts a `server.js` that is not in the repository.
- Identity, durable storage and AI inference services, which the design assigns to eSec, eDB and eAI. The Flutter service apps nevertheless use Firebase for sign-in and data ([`mobile-apps/eserviceapps/pubspec.yaml`](../../mobile-apps/eserviceapps/pubspec.yaml)).
- A gateway operator UI. The component catalog names "gateway UI/eApps" as the Operator UX home, but no eApps component implements it (see the [README traceability](README.md#design-flow-traceability)).

## Context diagram

Current state. Dashed edges are relations the design expects but the repository does not implement yet.

```mermaid
flowchart TB
  user["User or visitor (browser, phone, desktop)"] --> pages["GitHub Pages site"]
  subgraph EAPPS["eApps repository"]
    catalog["data/apps.json + schemas"]
    store["index.html, js/marketplace.js"]
    native["apps/, core/, port/ (C11 + LVGL)"]
    flutter["mobile-apps/ (Flutter)"]
    platform["web-apps/, browser-extensions/, dev-tools/, cli-tools/, enterprise/"]
    copies["desktop-apps/ and extensions/ (copies)"]
  end
  catalog --> store --> pages
  native -->|"optional, via EAPPS_EOS_ROOT"| eos["eos (hal/include)"]
  native --> lvgl["LVGL (FetchContent or submodule)"]
  native --> sdl2["SDL2 (desktop port)"]
  native -->|"apps/ebot HTTP, 127.0.0.1:8080 default"| eai["eAI eBot server"]
  flutter --> firebase["Firebase services (outside the organisation)"]
  gh["GitHub Actions and Releases"] -->|"release-app.yml writes version"| catalog
  gh -->|"repository_dispatch"| others["eosim, ebuild, eos"]
  stack["embeddedos-stack (composer)"] -.->|"target: pinned refs and selected artifacts (ADR-203, EI21, EI32)"| catalog
  apid["eos-apid operator API (Z2, owner TBD)"] -.->|"design: Operator UX names eApps; no implementation"| native
```

## Deployment and build targets

| Target | How it is produced | Evidence at 0cb927e |
| --- | --- | --- |
| Storefront (GitHub Pages) | [`deploy-marketplace.yml`](../../.github/workflows/deploy-marketplace.yml) uploads the repository root (`path: '.'`) on pushes to `master` touching `index.html`, `css/`, `js/`, `data/`, `assets/` | Last three runs succeeded (latest 2026-10-13, `gh run list --workflow deploy-marketplace.yml`) |
| Project site (same Pages site) | [`deploy-pages.yml`](../../.github/workflows/deploy-pages.yml) uploads `docs/site` on pushes touching `docs/site/**` | Workflow present; runs not checked |
| Web apps (same Pages site) | [`build-web-apps.yml`](../../.github/workflows/build-web-apps.yml) assembles `web-apps/` into `site` and deploys on pushes touching `web-apps/**` | Workflow present; runs not checked |
| Native suite on Linux, macOS, Windows (SDL2) | `cmake -B build -DBUILD_TESTING=ON` per [`README.md`](../../README.md) | `ci.yml` job `build` ran green at 0cb927e (run 49475229319): 12 of 12 `ctest` tests passed on Linux and macOS, 11 of 11 on Windows. Logs show `Skipping eapps_port: <eos/hal_extended.h> not found` (Linux, macOS) and `Skipping eapps_port: SDL2 not found` (Windows), so the port library and the `eapps_suite` executable were not built |
| EoS cross-build | [`cmake/eos.cmake`](../../cmake/eos.cmake); port sources [`port/eos/`](../../port/eos) | Not built in `ci.yml`; [`release-native.yml`](../../.github/workflows/release-native.yml) (manual dispatch) has a `build-eos` job; not verified |
| WebAssembly, Android, iOS, TV | Toolchain files in [`cmake/`](../../cmake); ports in [`port/`](../../port) | [`mobile-test.yml`](../../.github/workflows/mobile-test.yml) cross-compiles Android, iOS and TV weekly; its last three runs failed (`gh run list --workflow mobile-test.yml`) |
| Installers (NSIS, DMG, DEB, RPM) | CPack settings in [`CMakeLists.txt`](../../CMakeLists.txt); [`scripts/build-installers.sh`](../../scripts/build-installers.sh); [`release-suite-installers.yml`](../../.github/workflows/release-suite-installers.yml) | Not verified; no installer asset found on recent releases |
| Flutter APK and app bundle | [`build-mobile.yml`](../../.github/workflows/build-mobile.yml) builds from `service-apps/` (Flutter 3.24.0); [`release-app.yml`](../../.github/workflows/release-app.yml) job `build-mobile` (Flutter `3.x`) | Not verified |
| Browser extensions, VS Code extension, CLI packages, enterprise images | [`build-browser-extensions.yml`](../../.github/workflows/build-browser-extensions.yml), [`build-vscode-extension.yml`](../../.github/workflows/build-vscode-extension.yml), [`build-cli-tools.yml`](../../.github/workflows/build-cli-tools.yml), [`build-enterprise.yml`](../../.github/workflows/build-enterprise.yml), called by [`release-all.yml`](../../.github/workflows/release-all.yml) | Not verified |
| Per-app tag releases | [`release-app.yml`](../../.github/workflows/release-app.yml) on any `*-v*` tag | GitHub lists 162 releases; latest suite release `v1.9.0` carries one asset, a promo video (`gh release view v1.9.0`) |

## Current state

- Maturity is Experimental (adoption map; [`README.md`](../../README.md) "Status").
- The catalog validator and C unit tests run in CI ([`.github/workflows/ci.yml`](../../.github/workflows/ci.yml), jobs `validate-apps`, `build`, `build-categories`, `sanitize`, `js-ts-lane`).
- Catalog entries are hand-curated or written by `release-app.yml`; [`scripts/generate_apps_json.py`](../../scripts/generate_apps_json.py) no longer reproduces [`data/apps.json`](../../data/apps.json) (open issue [#83](https://github.com/embeddedos-org/eApps/issues/83)).
- The vendored copies under [`desktop-apps/`](../../desktop-apps) record their origin as branch links in [`desktop-apps/README.md`](../../desktop-apps/README.md), with no pinned commit or digest; that README still lists `eostudio/` and `eosim/` folders that are not present.
- Three workflows publish different contents to the one GitHub Pages site: the repository root, `docs/site` and the assembled web apps.
- The catalog lists six `health` products whose `repo` values (`HealthKey-Ulta`, `HEALTH-BAND-Neuro`) are not organisation repositories.

## Target state (v10.2.1)

- eApps is the optional application catalog and distribution point for **compatible signed packages** (`architecture.md` ownership table). Catalog entries carry digest, signature and compatibility fields (EI21, ADR-203 decision 7).
- No copied component trees: eDB, eBrowser and eOffice, including the eOffice integrations, are consumed by pinned reference (EI21; ADR-203 verification row "Vendored-copy check" in eApps `ci.yml`).
- The catalog reflects artifacts that went through composition (stage 6) and release (stage 7): `diagrams/02-ownership-and-dependencies.mmd` shows node DEP "Selected stack artifact" feeding node PORTAL "eApps, docs and portals: verified catalog" (ADR-203, EI32).
- Applications run as Z3 workloads with per-app permissions; they hold no device, maintenance or signing authority, and they deny the forbidden flows F28 to F31 that apply to them (ADR-207; [SECURITY-ARCHITECTURE.md](SECURITY-ARCHITECTURE.md)).
- The responsibilities the annexes give eApps (Operator UX, V1037, F03, S2-26, S2-27, G01 adapter, K05) are implemented with evidence or reassigned by a design change.
- eApps ratifies ADR-203 by reference in `decisions/RATIFY-ADR-203.md`.

## Gaps

| Gap | Evidence | Tracked by |
| --- | --- | --- |
| Copies of eDB, eBrowser and eOffice instead of pinned references | [`desktop-apps/`](../../desktop-apps) (182 tracked files); [`desktop-apps/README.md`](../../desktop-apps/README.md) "Origin" table uses branch links | EI21 |
| Catalog lists OS and simulator images that eApps does not own and that exist only as placeholder releases | 13 entries with `category: os-images` in [`data/apps.json`](../../data/apps.json); [`dist/eos-liveusb-README.txt`](../../dist/eos-liveusb-README.txt) | [eApps#106](https://github.com/embeddedos-org/eApps/issues/106), EI32 |
| Catalog lists products from repositories outside the organisation (`health` category); the design has no admission rule for catalog entries | [`data/apps.json`](../../data/apps.json); `gh api repos/embeddedos-org/HealthKey-Ulta` returns 404 | tracked in [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| Catalog is not derived from selected stack artifacts; eApps is not pinned by any composer manifest | [`.github/workflows/release-app.yml`](../../.github/workflows/release-app.yml) job `update-catalog` | [eApps#106](https://github.com/embeddedos-org/eApps/issues/106), EI32 |
| The design names no stage or contract for releasing, installing or updating an application package | End-to-end flow names eApps only in stage 10; EC09 covers firmware | [eApps#106](https://github.com/embeddedos-org/eApps/issues/106), EI32 |
| The Operator UX home the catalog gives eApps has no implementation and no backlog item | `component-catalog.md` "Operator UX"; register V1037; `architecture.md` L9 | tracked in [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| Port layer and EoS port are not compiled in CI | Run 49475229319 log: `Skipping eapps_port`; [`port/CMakeLists.txt`](../../port/CMakeLists.txt) | [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| Three workflows deploy different artifacts to one GitHub Pages site | [`deploy-marketplace.yml`](../../.github/workflows/deploy-marketplace.yml) `path: '.'`; [`deploy-pages.yml`](../../.github/workflows/deploy-pages.yml) `path: docs/site`; [`build-web-apps.yml`](../../.github/workflows/build-web-apps.yml) `path: site` | tracked in [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| Flutter service apps, `service-apps/`, enterprise templates and SaaS integration folders have no owner or zone in the design | [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md) | tracked in [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| GitHub release titles make claims the audited maturity does not support | `gh release list`: "v1.4.0 — Production Ready", "v1.9.0 — All Tests Passing"; adoption map maturity Experimental | EI16 |
| Existing documents disagree with the code on app counts and layout | [`docs/architecture.md`](../architecture.md) "38 Apps"; [`SECURITY.md`](../../SECURITY.md) "all 38 applications"; [`CMakeLists.txt`](../../CMakeLists.txt) CPack "41 embedded apps"; 46 folders under [`apps/`](../../apps) | [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
