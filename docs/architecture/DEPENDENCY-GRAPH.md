# eApps: Dependency graph

- Status: Proposed
- Last verified against: master at 0cb927e
- Organisation design: EoS v10.2.1 (`.github/docs/ecosystem/`)

## Build and runtime dependencies

### Native lane

| Dependency | Version or pin | Where it is pinned | Used by |
| --- | --- | --- | --- |
| CMake | 3.14 or newer | [`CMakeLists.txt`](../../CMakeLists.txt) `cmake_minimum_required(VERSION 3.14)` | Native build |
| C compiler | C11 (`CMAKE_C_STANDARD 11`, required); `-Wall -Wextra -Wno-unused-parameter`, `/W3` on MSVC | [`CMakeLists.txt`](../../CMakeLists.txt) | Native build |
| LVGL | Branch `release/v9.2`, shallow clone, when the submodule is absent; `.S` sources stripped | [`CMakeLists.txt`](../../CMakeLists.txt) `FetchContent_Declare(lvgl ...)` | All native apps and ports |
| LVGL (submodule) | Branch `release/v9.1`; no gitlink is committed (`git ls-files -s extern` lists only `lv_conf.h` and `lvgl.h`) | [`.gitmodules`](../../.gitmodules) | Same; not used at 0cb927e because the gitlink is absent |
| LVGL configuration | Repository copy (`LV_COLOR_DEPTH` 16, `LV_MEM_SIZE` 64 KiB) | [`extern/lv_conf.h`](../../extern/lv_conf.h) | Native build |
| SDL2 | `libsdl2-dev` and `brew install sdl2`, unpinned; installers declare SDL2 2.0.14 or newer | [`port/CMakeLists.txt`](../../port/CMakeLists.txt) (`find_package(SDL2)`, `pkg_check_modules`); [`CMakeLists.txt`](../../CMakeLists.txt) `CPACK_DEBIAN_PACKAGE_DEPENDS`, `CPACK_RPM_PACKAGE_REQUIRES`; [`ci.yml`](../../.github/workflows/ci.yml) install steps | Desktop port |
| eos HAL headers (`<eos/hal_extended.h>`) | Unpinned; path `${CMAKE_SOURCE_DIR}/../eos` by default | [`port/CMakeLists.txt`](../../port/CMakeLists.txt) cache variable `EAPPS_EOS_ROOT` | SDL2 and EoS ports |
| `libm`, `winhttp` | System libraries | [`core/common/CMakeLists.txt`](../../core/common/CMakeLists.txt), [`core/network/CMakeLists.txt`](../../core/network/CMakeLists.txt) | Core libraries |
| Cross toolchains | `arm-none-eabi-` prefix by default; Android NDK API 26, ABI `arm64-v8a` | [`cmake/eos.cmake`](../../cmake/eos.cmake), [`cmake/android.cmake`](../../cmake/android.cmake) | EoS and Android builds |
| Emscripten SDK | 3.1.51 | [`release.yml`](../../.github/workflows/release.yml), [`release-native.yml`](../../.github/workflows/release-native.yml) (`mymindstorm/setup-emsdk@v16`) | WebAssembly build |

### Catalog, web and JavaScript lanes

| Dependency | Version or pin | Where it is pinned | Used by |
| --- | --- | --- | --- |
| Python | 3.12 in CI; scripts use the standard library | [`ci.yml`](../../.github/workflows/ci.yml) `python-version: "3.12"` | Validator, tests |
| pytest | Unpinned (`pip install --upgrade pytest`) | [`ci.yml`](../../.github/workflows/ci.yml) | Web-app tests |
| Node.js, pnpm | Node 20; pnpm 9 | [`ci.yml`](../../.github/workflows/ci.yml) (`setup-node`, `pnpm/action-setup@v6` `version: 9`) | Web-app tests, `js-ts-lane` |
| Browser minimums | Chrome 102 (`minimum_chrome_version`); Firefox 109.0 (`strict_min_version`) | [`browser-extensions/ebot/manifest.json`](../../browser-extensions/ebot/manifest.json); [`updates/firefox-updates.json`](../../updates/firefox-updates.json) | Extensions |
| VS Code engine | `^1.85.0` | [`dev-tools/ebot/vscode/package.json`](../../dev-tools/ebot/vscode/package.json) | IDE plugins |
| IntelliJ Gradle plugin | `org.jetbrains.intellij` 1.16.0 | [`extensions/jetbrains/build.gradle.kts`](../../extensions/jetbrains/build.gradle.kts) | JetBrains integration |
| CLI packages | Python `click>=8.1`, `rich>=13.0`, Python 3.9 or newer; Node `commander ^12.0.0`, `chalk ^5.3.0`, `ora ^7.0.1` | [`cli-tools/essh/pyproject.toml`](../../cli-tools/essh/pyproject.toml), [`cli-tools/ebot/package.json`](../../cli-tools/ebot/package.json) | CLI tools |

### Flutter lane

| Dependency | Version or pin | Where it is pinned | Used by |
| --- | --- | --- | --- |
| Flutter SDK | 3.24.0 in [`build-mobile.yml`](../../.github/workflows/build-mobile.yml) (`FLUTTER_VERSION`); `3.x` in [`release-app.yml`](../../.github/workflows/release-app.yml) | Workflow files | Mobile builds |
| Dart SDK | `>=3.0.0 <4.0.0` (template apps), `>=3.2.0 <4.0.0` (`eserviceapps`) | For example [`mobile-apps/dice/pubspec.yaml`](../../mobile-apps/dice/pubspec.yaml), [`mobile-apps/eserviceapps/pubspec.yaml`](../../mobile-apps/eserviceapps/pubspec.yaml) | Mobile apps |
| Firebase packages | Caret ranges, for example `firebase_core ^2.24.2`, `firebase_auth ^4.16.0`, `cloud_firestore ^4.14.0`, `firebase_messaging ^14.7.9`, `firebase_storage ^11.6.0` | [`mobile-apps/eserviceapps/pubspec.yaml`](../../mobile-apps/eserviceapps/pubspec.yaml) | Service apps |
| Other pub packages | Caret ranges (`flutter_riverpod ^2.4.9`, `go_router ^13.0.0`, `google_maps_flutter ^2.5.3`, `geolocator ^11.0.0`, and others) | Same file | Service apps |

### Copied components and tooling

| Dependency | Version or pin | Where it is pinned | Used by |
| --- | --- | --- | --- |
| eDB copy | `edb` 3.0.1, Python 3.11 or newer, dependencies by lower bound (for example `fastapi>=0.110.0`) | [`desktop-apps/edb/pyproject.toml`](../../desktop-apps/edb/pyproject.toml) | Vendored eDB |
| eOffice copy | pnpm workspace | [`desktop-apps/eoffice/pnpm-workspace.yaml`](../../desktop-apps/eoffice/pnpm-workspace.yaml), [`desktop-apps/eoffice/package.json`](../../desktop-apps/eoffice/package.json) | Vendored eOffice |
| Pandoc | 3.6.1 | [`book-build.yml`](../../.github/workflows/book-build.yml) `PANDOC_VERSION` | Book PDF |
| Manim, edge-tts, mutagen | `manim==0.18.1`; others unpinned | [`video-build.yml`](../../.github/workflows/video-build.yml) | Promo video |
| EoSim | 3.0.2 through `install-eosim@master` in [`release-native.yml`](../../.github/workflows/release-native.yml); unversioned in [`eosim-sanity.yml`](../../.github/workflows/eosim-sanity.yml) | Workflow files | Scheduled sanity jobs |
| GitHub Actions | Version tags: `actions/checkout@v7` (103 uses) and `@v4` (1), `actions/upload-artifact@v4`, `actions/setup-python@v5`, `softprops/action-gh-release@v2`, `sigstore/cosign-installer@v3`, `mymindstorm/setup-emsdk@v16`, `subosito/flutter-action@v2`, `ossf/scorecard-action@v2.4.4` and others; one commit-SHA pin: `embeddedos-org/.github/.github/workflows/linked-issue-policy.yml@9c70a24` | Workflow files under [`.github/workflows/`](../../.github/workflows) | CI and release |

Lock files: none. `git ls-files` finds no `package-lock.json`, `pnpm-lock.yaml`, `yarn.lock`, `pubspec.lock`, `poetry.lock`, `uv.lock` or `requirements*.txt` at 0cb927e, for 38 `package.json`, 37 `pubspec.yaml` and 15 `pyproject.toml` or `setup.py` files. Compose Multiplatform versions for the Kotlin modules are not pinned anywhere in the repository (no Gradle root).

## Organisation repositories consumed and consuming

| Repository | Direction | Mechanism | Pinned? |
| --- | --- | --- | --- |
| eos | Consumed | HAL headers from a sibling checkout ([`port/CMakeLists.txt`](../../port/CMakeLists.txt)); `eos_backend_sdl2_register`, `eos_display_*`, `eos_touch_*`, `eos_task_*` called in [`port/sdl2/`](../../port/sdl2) and [`port/eos/`](../../port/eos) | No |
| eDB | Copied | [`desktop-apps/edb/`](../../desktop-apps/edb) (version 3.0.1 in its `pyproject.toml`) | No (copy; added in commit `1bd64d4`) |
| eBrowser | Copied | [`desktop-apps/ebrowser/`](../../desktop-apps/ebrowser) | No (copy) |
| eOffice | Copied | [`desktop-apps/eoffice/`](../../desktop-apps/eoffice); ten integration folders in [`extensions/`](../../extensions) (merge commit `6e8d178`); [`dist/eoffice-firefox-1.0.0.xpi`](../../dist/eoffice-firefox-1.0.0.xpi), [`dist/eoffice-vscode-1.0.0.vsix`](../../dist/eoffice-vscode-1.0.0.vsix); update manifests in [`updates/`](../../updates) | No (copy) |
| eServiceApps (former repository) | Absorbed | Flutter apps in [`mobile-apps/`](../../mobile-apps) and [`service-apps/`](../../service-apps) per [`mobile-apps/README.md`](../../mobile-apps/README.md); the repository no longer exists (`gh api repos/embeddedos-org/eServiceApps` returns 404) | Not applicable; eApps is now the only copy |
| EoSim | Consumed (scheduled jobs) | `embeddedos-org/.github/.github/actions/install-eosim@master` in [`eosim-sanity.yml`](../../.github/workflows/eosim-sanity.yml), [`simulation-test.yml`](../../.github/workflows/simulation-test.yml), [`release-native.yml`](../../.github/workflows/release-native.yml) | No (`@master`) |
| eAI | Consumed at run time | eBot HTTP client ([`apps/ebot/ebot.h`](../../apps/ebot/ebot.h)) | Not applicable; no contract row |
| .github | Consumed | `install-eosim` composite action (`@master`); `linked-issue-policy.yml` reusable workflow (commit `9c70a24`) | Partly |
| eosim, ebuild, eos | Notified | `repository_dispatch` event `dependency-update` from [`cross-repo-dispatch.yml`](../../.github/workflows/cross-repo-dispatch.yml) | Not applicable |
| embeddedos-stack | Consuming (listing only) | `ecosystem.json` lists eApps as type `web`; no `manifests/*.yml` pins eApps ([eApps#106](https://github.com/embeddedos-org/eApps/issues/106) evidence, 2026-12-15) | No |

External services: Firebase (Authentication, Firestore, Messaging, Storage) for the Flutter apps; GitHub Pages and Releases for distribution; container images `embeddedos/<tool>` referenced by [`enterprise/`](../../enterprise) templates (not built from this repository).

## Dependency diagram

Current state. Dashed edges are copies or unpinned references.

```mermaid
graph LR
  eapps["eApps"]
  lvgl["LVGL (branch release/v9.2)"]
  sdl["SDL2 (system package)"]
  eos["eos (sibling path ../eos)"]
  edb["eDB"]
  ebr["eBrowser"]
  eof["eOffice"]
  esvc["eServiceApps (former repo, absorbed)"]
  esim["EoSim (install-eosim@master)"]
  eai["eAI eBot server (HTTP)"]
  gh[".github (linked-issue-policy@9c70a24)"]
  fb["Firebase (external)"]
  stack["embeddedos-stack"]
  eapps --> lvgl
  eapps --> sdl
  eapps -.->|"HAL headers, unpinned"| eos
  eapps -.->|"copy in desktop-apps/edb"| edb
  eapps -.->|"copy in desktop-apps/ebrowser"| ebr
  eapps -.->|"copies in desktop-apps/eoffice and extensions/"| eof
  esvc -.->|"merged into mobile-apps/, service-apps/"| eapps
  eapps -.->|"scheduled sanity jobs"| esim
  eapps -->|"apps/ebot"| eai
  eapps --> gh
  eapps -->|"Flutter service apps"| fb
  stack -.->|"ecosystem.json listing only"| eapps
```

## Licence notes

- eApps is MIT ([`LICENSE`](../../LICENSE), [`NOTICE`](../../NOTICE)). Other files state Apache 2.0: [`docs/book/book.md`](../book/book.md) ("Apache License 2.0"), [`cli-tools/essh/pyproject.toml`](../../cli-tools/essh/pyproject.toml) and [`cli-tools/ebot/package.json`](../../cli-tools/ebot/package.json) (`Apache-2.0`). EI35 asks for one licence statement.
- The eDB copy carries its own MIT licence ([`desktop-apps/edb/LICENSE`](../../desktop-apps/edb/LICENSE)); [`mobile-apps/eserviceapps/LICENSE`](../../mobile-apps/eserviceapps/LICENSE) and each [`extensions/*/LICENSE`](../../extensions/slack/LICENSE) carry their own files. The eBrowser and eOffice copies in `desktop-apps/` carry no licence file inside their folders; their upstream licences are not verified here.
- LVGL, SDL2, Firebase SDK and pub package licences are not recorded in this repository; the SBOM text in [`.github/workflows/release.yml`](../../.github/workflows/release.yml) lists LVGL and SDL2 without licence fields. Register K05 (licence and entitlement inventory) has no implementation (see [README](README.md#design-flow-traceability)).

## Current state

Dependencies are taken by branch, by version range, by `@master` or by copy. The only commit-pinned reference is the `.github` linked-issue reusable workflow. There are no lock files. The CI native build does not have the eos headers, so the port layer is skipped (run 49475229319). The Flutter service apps depend on `lib/core/` modules that are not tracked in the repository.

## Target state (v10.2.1)

- Organisation components are consumed by pinned reference with digests, and for eApps with signature and compatibility fields (ADR-203 decision 7, EI21). No copied component trees (ADR-203 verification row, eApps `ci.yml`).
- Component versions that go together are chosen by embeddedos-stack (`stack.lock`, `release.json`, EC08), not by eApps (ADR-203 decision 1).
- The eos HAL dependency is a pinned reference consistent with eos ADR-017 and ADR-019 as cited in ADR-203, and eApps is recorded as a consumer when the HAL changes (EI23).
- Releases publish an SBOM generated from the resolved dependencies (EC07; ADR-205; EI27), and licence data is kept per artifact (register K05, V1033; EI35).
- Third-party actions are pinned to immutable references (end-to-end flow, stage 7).

## Gaps

| Gap | Evidence | Tracked by |
| --- | --- | --- |
| Copies of eDB, eBrowser and eOffice instead of pinned references | [`desktop-apps/`](../../desktop-apps) | EI21 |
| eOffice integration copies in `extensions/` are outside the design's vendored-copy count | [`extensions/`](../../extensions); `architecture.md` eApps row (182 files) | tracked in [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| eos and EoSim consumed without pins | [`port/CMakeLists.txt`](../../port/CMakeLists.txt) `EAPPS_EOS_ROOT`; `install-eosim@master` (13 uses) | [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| eApps is not recorded as an eos HAL consumer (EC04, EI23) | [`port/sdl2/lv_port_disp_sdl2.c`](../../port/sdl2/lv_port_disp_sdl2.c); `contract-index.csv` EC04 | tracked in [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| LVGL taken by branch, with two different branches in two places; no lock files for JS, Dart or Python | [`.gitmodules`](../../.gitmodules) `release/v9.1`; [`CMakeLists.txt`](../../CMakeLists.txt) `release/v9.2` | [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| Flutter service apps depend on tracked in [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) `lib/core/` modules | `git ls-files mobile-apps/*/lib/core` (none) | tracked in [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| eApps is listed by the composer but not pinned in any stack manifest | embeddedos-stack `ecosystem.json`; no `manifests/*.yml` entry | [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| Licence statements differ between files | [`LICENSE`](../../LICENSE) MIT; [`docs/book/book.md`](../book/book.md), [`cli-tools/essh/pyproject.toml`](../../cli-tools/essh/pyproject.toml) Apache 2.0 | EI35 |
| No single version source | [`CMakeLists.txt`](../../CMakeLists.txt) `VERSION 2.1.0`; [`core/common/include/eapps/version.h`](../../core/common/include/eapps/version.h) `2.0.0`; [`data/apps.json`](../../data/apps.json) `meta.version` 1.8.0; [`service-apps/pubspec.yaml`](../../service-apps/pubspec.yaml) 1.9.0; CLI tools 3.0.1; latest tag `v1.9.0` | EI35; [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
