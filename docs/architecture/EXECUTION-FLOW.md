# eApps: Execution flow

- Status: Proposed
- Last verified against: master at 0cb927e
- Organisation design: EoS v10.2.1 (`.github/docs/ecosystem/`)

## Entry points

| Entry point | Path | What it does |
| --- | --- | --- |
| Catalog validator | [`scripts/validate_apps.py`](../../scripts/validate_apps.py) | `python3 scripts/validate_apps.py data/apps.json [registry.json]`; prints `OK: ...` and exits 0, or prints the violations and exits 1 |
| Storefront | [`index.html`](../../index.html), [`js/marketplace.js`](../../js/marketplace.js) | On `DOMContentLoaded`, `init()` fetches `data/apps.json`, then `renderStats`, `renderFilters` and `renderGrid` build the page |
| Desktop native main | [`port/sdl2/main_sdl2.c`](../../port/sdl2/main_sdl2.c) | Registers the eos SDL2 backend, `lv_init()`, display and input ports, `eapps_suite_init()`, then the `lv_timer_handler()` loop |
| EoS native main | [`port/eos/main_eos.c`](../../port/eos/main_eos.c) | Calls `eapps_theme_init(false)` and `eapps_registry_init()`; HAL initialisation, LVGL initialisation and the loop body are comments |
| Web main | [`port/web/main_web.c`](../../port/web/main_web.c) | Calls `eapps_theme_init(false)` and `eapps_registry_init()`; `emscripten_set_main_loop` is commented out |
| Android, iOS, TV mains | [`port/android/main_android.c`](../../port/android/main_android.c) (`android_main`), [`port/ios/main_ios.c`](../../port/ios/main_ios.c), [`port/tv/main_tv.c`](../../port/tv/main_tv.c) (`eapps_tv_init`, `eapps_tv_step`, `eapps_tv_deinit`) | `lv_init()`, ports, `eapps_suite_init()` |
| Standalone app executables | `<app>_standalone` targets in each `apps/<app>/CMakeLists.txt` | Built with `-DEAPPS_BUILD_STANDALONE=ON` when `eapps_port` exists |
| App lifecycle | [`core/common/include/eapps/types.h`](../../core/common/include/eapps/types.h) | `init(parent)` returns `bool`; `deinit`, `on_show`, `on_hide` |
| eBot CLI | `ebot_cli_main(argc, argv)` in [`apps/ebot/ebot.c`](../../apps/ebot/ebot.c) | One-shot or interactive chat against the eAI server |
| Test runners | `ctest` via [`tests/CMakeLists.txt`](../../tests/CMakeLists.txt); `python3 -m unittest` and `pytest` per file; [`run_all_tests.py`](../../run_all_tests.py) | C unit tests, Python suites |
| Installer build | [`scripts/build-installers.sh`](../../scripts/build-installers.sh) `[linux\|windows\|macos\|all]` | CMake configure, build and CPack |
| Flutter apps | `lib/main.dart` in each [`mobile-apps/`](../../mobile-apps) project | Flutter entry point |
| Web apps | `index.html` in each [`web-apps/`](../../web-apps) folder | Inline script starts on load |
| CLI tools | [`cli-tools/`](../../cli-tools) | Python tools expose a `click` group with a `status` command; Node tools declare a `bin` entry with no tracked script |

## Main sequence diagrams

### Desktop start-up (current code path)

```mermaid
sequenceDiagram
  participant OS as "Host OS"
  participant M as "port/sdl2/main_sdl2.c"
  participant E as "eos SDL2 backend (eos repo)"
  participant L as "LVGL"
  participant S as "eapps_suite_init()"
  OS->>M: main()
  M->>E: eos_backend_sdl2_register()
  E-->>M: 0 or error (non-zero returns 1)
  M->>L: lv_init(), display and input port init
  M->>S: eapps_suite_init()
  Note over S: Declared extern, no definition in this repository at 0cb927e
  loop until SDL_QUIT
    M->>L: lv_timer_handler()
  end
```

### eBot request (current code path)

```mermaid
sequenceDiagram
  participant U as "User (GUI or CLI)"
  participant B as "apps/ebot/ebot.c"
  participant S as "eAI eBot server"
  U->>B: ebot_send_message(state, text)
  B->>B: ebot_add_message(USER)
  B->>S: POST /v1/chat with JSON body over TCP
  alt connect or send fails
    B-->>U: return -1
  else reply received
    S-->>B: HTTP response, JSON field response or text
    B->>B: store reply, record tool_call if present
    B-->>U: return 0
  end
```

### Per-app tag release (current workflow)

```mermaid
sequenceDiagram
  participant Dev as "Maintainer"
  participant GH as "GitHub"
  participant RA as "release-app.yml"
  participant Cat as "data/apps.json"
  participant DM as "deploy-marketplace.yml"
  Dev->>GH: push tag APPID-vX.Y.Z
  GH->>RA: parse-tag (rejects non x.y.z versions)
  RA->>RA: build-desktop, build-mobile or build-extension (selected by app id)
  RA->>GH: create-release (no files attached)
  RA->>Cat: update-catalog commits new version to master
  Cat->>DM: push to master touching data/
  DM->>GH: deploy Pages (path '.')
```

## Build, test and release flow through the workflows

The organisation allows only `ci.yml`, `pr-policy.yml`, `codeql.yml`, `scorecard.yml`, `scheduled.yml`, `release.yml` and `docs.yml`, with PR jobs behind the `.github` reusable workflow guard and approval gate (`.github` `governance/workflows.json`; backlog EI18). At 0cb927e eApps has 31 workflow files; four have allowlisted names (`ci.yml`, `codeql.yml`, `scorecard.yml`, `release.yml`). [`ci.yml`](../../.github/workflows/ci.yml) does not call the reusable workflow guard or the approval gate. Consolidation is open in [#101](https://github.com/embeddedos-org/eApps/issues/101).

| Workflow | Trigger | Jobs | Recent result |
| --- | --- | --- | --- |
| [`ci.yml`](../../.github/workflows/ci.yml) | push to `main`, `master`, `develop`; PR to `main`, `master`; dispatch; `repository_dispatch: dependency-update` | `validate-apps` (validator, `test_app_metadata.py`, `test_generate_apps_total.py`, seven web and format tests), `build` (Ubuntu, Windows, macOS: `cmake -B build -DBUILD_TESTING=ON`, `cmake --build`, `ctest`), `build-categories` (six `EAPPS_BUILD_*` isolations with the suite off), `sanitize` (ASan and UBSan build and `ctest`), `js-ts-lane` (web-apps, browser-extensions, desktop-apps lint and build) | Green at 0cb927e (run 49475229319) |
| [`codeql.yml`](../../.github/workflows/codeql.yml) | push and PR to `master`, `main`, `develop`; weekly | `analyze-c-cpp`, `analyze-js-ts` | Not checked here |
| [`scorecard.yml`](../../.github/workflows/scorecard.yml) | weekly; push to `main`, `master`; dispatch | `analysis` | Not checked here |
| [`release.yml`](../../.github/workflows/release.yml) | tag `v*.*.*` | `validate`, `cross-compile` (per arch), `build-wasm` (emsdk 3.1.51), `release` (checksums, SBOM text, cosign, no-overwrite check, GitHub Release) | Last three runs (v1.7.0 to v1.9.0) failed |
| [`release-app.yml`](../../.github/workflows/release-app.yml) | tag `*-v*` | `parse-tag`, `build-desktop`, `build-mobile`, `build-extension`, `create-release`, `update-catalog` | Last three runs succeeded (2026-04-04) |
| [`deploy-marketplace.yml`](../../.github/workflows/deploy-marketplace.yml) | push to `master` on storefront or `data/` paths; dispatch | `deploy` (Pages, `path: '.'`) | Last three runs succeeded (latest 2026-10-13) |
| [`deploy-pages.yml`](../../.github/workflows/deploy-pages.yml) | push to `master` on `docs/site/**`; dispatch | `deploy` (Pages, `path: docs/site`) | Not checked here |
| [`build-web-apps.yml`](../../.github/workflows/build-web-apps.yml) | push to `master` on `web-apps/**`; dispatch; call | `discover`, `build`, `assemble-and-deploy` (Pages, `path: site`) | Not checked here |
| [`ci-native.yml`](../../.github/workflows/ci-native.yml) | push and PR to `main` on native paths | `build-linux`, `build-windows`, `build-web` | Does not run: the default branch is `master` |
| [`cross-repo-dispatch.yml`](../../.github/workflows/cross-repo-dispatch.yml) | push to `master`, `main` | `dispatch` (`dependency-update` to eosim, ebuild, eos) | Not checked here |
| [`eosim-sanity.yml`](../../.github/workflows/eosim-sanity.yml) | daily 04:00; dispatch | `install-validate`, `eos-simulation`, `nested-guest-install`, `windows-sanity`, `macos-sanity`, `sanity-gate` | Green at 0cb927e (run 49716057646) |
| [`simulation-test.yml`](../../.github/workflows/simulation-test.yml) | daily 03:00; dispatch | `eos-platforms`, `cross-platform`, `eapps-on-eosim`, `simulation-gate` | Green at 0cb927e (run 49706381266) |
| [`mobile-test.yml`](../../.github/workflows/mobile-test.yml) | weekly; dispatch | `android-cross-compile`, `android-emulator-test`, `ios-cross-compile`, `ios-simulator-test`, `tv-cross-compile`, `eosim-mobile-validation`, `mobile-gate` | Last three runs failed (latest 2026-12-14) |
| [`nightly.yml`](../../.github/workflows/nightly.yml) | daily 02:00; dispatch | `full-build`, `sanitizers`, `web-build`, `eosim-nightly`, `sbom`, `nightly-report` | Last run 2026-04-10, failed |
| [`weekly.yml`](../../.github/workflows/weekly.yml) | weekly; dispatch | `native-full`, `category-isolation`, `eos-cross-full`, `wasm-build`, `eosim-full`, `gradle-build` (`./gradlew build` with no Gradle root), `dependency-audit`, `report` | Last run 2026-04-06, failed |
| [`release-all.yml`](../../.github/workflows/release-all.yml) | dispatch | Calls `build-mobile.yml`, `build-browser-extensions.yml`, `build-vscode-extension.yml`, `build-cli-tools.yml`, `build-web-apps.yml`, `build-enterprise.yml`, `build-desktop.yml`; `summary` | Not checked here |
| `build-*.yml` (seven files) | call; dispatch | For example [`build-desktop.yml`](../../.github/workflows/build-desktop.yml): `parse`, `build-eoffice`, `build-eostudio`, `build-eosim`, `build-eosim-docker`, `build-ebrowser`, `build-ebrowser-wasm`, `release`; [`build-mobile.yml`](../../.github/workflows/build-mobile.yml): `parse`, `build-android`, `build-ios`, `release` | Not checked here |
| [`release-native.yml`](../../.github/workflows/release-native.yml), [`release-suite.yml`](../../.github/workflows/release-suite.yml), [`release-suite-installers.yml`](../../.github/workflows/release-suite-installers.yml), [`stable-release.yml`](../../.github/workflows/stable-release.yml) | dispatch | Further release paths (native, suite, installers, stable) | Not checked here |
| [`sync-release-branch.yml`](../../.github/workflows/sync-release-branch.yml) | tag `vX.Y.Z` | `sync` | Not checked here |
| [`book-build.yml`](../../.github/workflows/book-build.yml), [`video-build.yml`](../../.github/workflows/video-build.yml) | push on `docs/book/**` or `promo/**`; release; dispatch | Book PDF (Pandoc 3.6.1); promo video (Manim 0.18.1) attached to releases | Not checked here |
| [`auto-assign.yml`](../../.github/workflows/auto-assign.yml), [`linked-issue.yml`](../../.github/workflows/linked-issue.yml) | pull request events | `assign`; `policy` (reusable `linked-issue-policy.yml` at commit `9c70a24`) | Not checked here |

Release paths: 14 workflow files call `softprops/action-gh-release` (`release.yml`, `release-app.yml`, `release-native.yml`, `release-suite.yml`, `release-suite-installers.yml`, `stable-release.yml`, six `build-*.yml` files, `book-build.yml` and `video-build.yml`). EI27 asks for exactly one tag-triggered release path in `release.yml`.

## Place in the end-to-end flow

| Stage | eApps involvement | Source |
| --- | --- | --- |
| Stages 1 to 3, 8 | None | No intent, plan, hardware or provisioning code |
| Stage 4: Native build | Own CMake and CPack builds, outside ebuild adapters | `ci.yml` jobs `build`, `build-categories`, `sanitize` |
| Stage 5: Verification | `ctest` and Python suites; no EC06 receipt; port layer not compiled | `ci.yml`; [ERROR-HANDLING.md](ERROR-HANDLING.md) |
| Stage 6: Composition | Not consumed: no stack manifest pins eApps, and the catalog is not derived from a lock | [eApps#106](https://github.com/embeddedos-org/eApps/issues/106), EI32 |
| Stage 7: Release | 14 workflow files publish to releases; suite release failing; per-app releases attach no files | EI27, [eApps#105](https://github.com/embeddedos-org/eApps/issues/105) |
| Stages 9 and 11: Deploy, update | Not named. No stage says how a catalog package reaches or is updated on a device | EI32 |
| Stage 10: Operate | Named as an optional application ("eApps, eBrowser, eOffice (optional applications)"); finding 19 records the vendored copies (EI21). The stage asks owners for forbidden-flow negative tests ("jobs TBD") | End-to-end flow, stage 10 |
| Stage 12: Feedback and change | Issue templates and the linked-issue policy | [`.github/ISSUE_TEMPLATE/`](../../.github/ISSUE_TEMPLATE), [`linked-issue.yml`](../../.github/workflows/linked-issue.yml) |

```mermaid
flowchart LR
  s4["Stage 4: native build (own CMake)"] --> s5["Stage 5: verification (ctest, pytest)"]
  s5 -.->|"no receipts"| s6["Stage 6: composition"]
  s6 -.-> s7["Stage 7: release"]
  s5 --> own["eApps release workflows (14 files)"]
  own --> ghrel["GitHub Releases"]
  s7 -.->|"target: verified catalog"| eapps["eApps catalog"]
  ghrel --> eapps
  eapps --> s10["Stage 10: operate (optional apps, Z3)"]
  s9["Stage 9: deploy"] -.->|"not specified for app packages"| s10
  s11["Stage 11: update"] -.->|"not specified for app packages"| s10
  s10 --> s12["Stage 12: issues"]
```

### Place in the build DAG (diagram 05)

`diagrams/05-build-dag.mmd` has no node for applications. The closest path is node FW "Firmware native build" for the EoS cross-build, then VERIFY "Declared test suites + artifact manifests", REL "Release candidate + SBOM + provenance", APPROVE "Independent review and signature" and LOCK "Published release + exact compatibility record". eApps does not enter at RES "Resolve project + target + exact lock" (no lock), produces no artifact manifest for VERIFY, writes a fixed-text SBOM for REL, and has no APPROVE step. Whether app packages belong in this DAG is part of EI32.

```mermaid
flowchart LR
  RES["RES: resolve + exact lock"] -.->|"not used"| FW["FW: native build"]
  own["eApps: cmake -B build (ci.yml)"] --> VERIFY["VERIFY: test suites + artifact manifests"]
  VERIFY -.->|"no manifests"| REL["REL: candidate + SBOM + provenance"]
  REL -.->|"SBOM is fixed text"| APPROVE["APPROVE: independent review and signature"]
  APPROVE -.->|"not present"| LOCK["LOCK: published release + compatibility record"]
```

### Place in the update and feedback loop (diagram 07)

In `diagrams/07-update-feedback.mmd`, eApps takes part in INC (incidents and requests arrive as issues), ISSUE (templates, linked-issue policy) and TEST (CI, outside allowlisted files). APPROVE "Approving review + release signature", STAGE "Authenticated distribution + local staging" and COMP "Compatibility, authority and maintenance mode valid?" have no app-package equivalent: catalog entries carry no compatibility or signature data, and no installer stages a package. TRIAL, COMMIT and REC are not defined for apps (EI32).

### Place in the qualification lanes (diagram 08)

In `diagrams/08-qualification-lanes.mmd`, eApps work sits in E0 "G0: inventory, contracts, ownership, security track EI15, claims EI16" (catalog claims, contract rows, owners) and E5 "G9: profile expansion" (EI32 is a G9 item). Register V1037 adds G3 and G6 gates for operator experience, which no lane assigns to eApps.

## Current state

- CI at 0cb927e is green (run 49475229319): catalog validation, the named Python tests, 12 C tests on Linux and macOS, category builds and sanitizers. The port layer and `eapps_suite` executable are skipped because the eos headers are absent.
- The EoS and web entry points are skeletons; the other mains call an undefined `eapps_suite_init()`.
- No suite release since v1.7.0 has produced build artifacts; the v1.9.0 release carries one promo video. Nightly and weekly schedules last ran in April 2026.
- Three workflows deploy different artifacts to the one GitHub Pages site.

## Target state (v10.2.1)

- All jobs live in allowlisted workflow files behind the reusable workflow guard and approval gate (EI18; [#101](https://github.com/embeddedos-org/eApps/issues/101)), with one tag-triggered release path in `release.yml` (EI27).
- `ci.yml` gains the ADR-203 "Vendored-copy check" (no copied component trees; catalog fields present) (EI21) and negative tests for the forbidden flows that apply to applications (stage 10 evidence lane).
- Application builds record typed results (ADR-208, EI28); releases go through the stage 7 path with independent review and signing (ADR-205) before an entry appears in the catalog (EI32).

## Gaps

| Gap | Evidence | Tracked by |
| --- | --- | --- |
| 27 of 31 workflow files are outside the allowlist; `ci.yml` has no workflow guard or approval gate | [`.github/workflows/`](../../.github/workflows); [`ci.yml`](../../.github/workflows/ci.yml) | EI18; [eApps#101](https://github.com/embeddedos-org/eApps/issues/101) |
| 14 workflow files call the GitHub Release action | `grep -c action-gh-release .github/workflows/*.yml` | EI27 |
| Three workflows deploy different artifacts to one GitHub Pages site | [`deploy-marketplace.yml`](../../.github/workflows/deploy-marketplace.yml), [`deploy-pages.yml`](../../.github/workflows/deploy-pages.yml), [`build-web-apps.yml`](../../.github/workflows/build-web-apps.yml) `upload-pages-artifact` paths | tracked in [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| `eapps_suite_init()` is called by four ports but defined nowhere; EoS and web mains are skeletons | `git grep eapps_suite_init`; [`port/eos/main_eos.c`](../../port/eos/main_eos.c) | [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| Port layer never compiled in CI | Run 49475229319 log line `Skipping eapps_port` | [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| Suite release workflow has failed for the last three tags; no release artifacts | `gh run list --workflow release.yml`; `gh release view v1.9.0` | [eApps#106](https://github.com/embeddedos-org/eApps/issues/106), EI27 |
| `weekly.yml` job `gradle-build` and `docs/platform-guide.md` call `./gradlew`, which is not tracked | [`weekly.yml`](../../.github/workflows/weekly.yml); [`docs/platform-guide.md`](../platform-guide.md) | tracked in [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| `ci-native.yml` targets a branch that is not the default | [`ci-native.yml`](../../.github/workflows/ci-native.yml) `branches: [main]` | [eApps#101](https://github.com/embeddedos-org/eApps/issues/101) |
| Application packages have no place in stages 7, 9 and 11, diagram 05 or the staging and compatibility steps of diagram 07 | End-to-end flow stage tables; `diagrams/05`, `diagrams/07` | [eApps#106](https://github.com/embeddedos-org/eApps/issues/106), EI32 |
| Stage 10 evidence lane does not say which forbidden flows apply to optional applications | End-to-end flow stage 10 "Evidence and CI lane" | tracked in [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
