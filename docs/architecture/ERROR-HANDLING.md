# eApps: Error handling

- Status: Proposed
- Last verified against: master at 0cb927e
- Organisation design: EoS v10.2.1 (`.github/docs/ecosystem/`)

## Error model and codes

eApps has no shared error-code namespace and does not use EC17 status and error codes. Each component reports failure in its own way:

| Component | Failure signal and codes | Path |
| --- | --- | --- |
| Catalog validator | `validate()` returns a list of violation strings; `main()` prints `N violation(s) in <path>:` and the list and returns 1, prints `registry error: ...` and returns 1 when the registry cannot be read, or prints `OK: <path> — N apps` and returns 0. Messages include `missing required top-level key`, `duplicate category id`, `duplicate app id`, `id ... must be lowercase slug`, `unknown category`, `bad version`, `platform must be a non-empty list`, `bad test_status`, `bad ai_capability name`, `bad ai_capability level`, `unknown ai_capability` and `meta.total_apps=N != actual M apps` | [`scripts/validate_apps.py`](../../scripts/validate_apps.py) |
| App registry | `eapps_registry_register` returns `false` for a null argument or when `EAPPS_MAX_APPS` (64) entries exist; `eapps_registry_find` and `eapps_registry_get_lifecycle` return `NULL` for an unknown ID; search and list functions return a count | [`core/common/src/registry.c`](../../core/common/src/registry.c), [`core/common/include/eapps/types.h`](../../core/common/include/eapps/types.h) |
| Expression parser | `eapps_expr_error_t`: `EAPPS_EXPR_OK`, `EAPPS_EXPR_ERR_SYNTAX`, `EAPPS_EXPR_ERR_DIV_ZERO`, `EAPPS_EXPR_ERR_UNKNOWN_FUNC`, `EAPPS_EXPR_ERR_PAREN_MISMATCH`, `EAPPS_EXPR_ERR_EMPTY`; `eapps_expr_error_str` gives the text | [`core/common/include/eapps/expr_parser.h`](../../core/common/include/eapps/expr_parser.h) |
| App lifecycle | `init(parent)` returns `bool` | [`core/common/include/eapps/types.h`](../../core/common/include/eapps/types.h) |
| HTTP API | Every platform function returns `-1` (unimplemented, marked `TODO`) | [`core/network/src/http_posix.c`](../../core/network/src/http_posix.c), [`http_win32.c`](../../core/network/src/http_win32.c), [`http_web.c`](../../core/network/src/http_web.c) |
| Preferences | `eapps_prefs_save` returns `bool`; getters return the caller's default when a key is absent | [`core/storage/include/eapps/prefs.h`](../../core/storage/include/eapps/prefs.h) |
| eBot | Every public function returns `0` on success and `-1` on a null argument, allocation failure, socket or connect failure, or a request error | [`apps/ebot/ebot.c`](../../apps/ebot/ebot.c) |
| eWiFi | Saved-network and lookup functions return `bool`, or an index or count; auto-connect state `ewifi_ac_state_t` includes `EWIFI_AC_RECONNECTING` and `EWIFI_AC_FAILED` | [`apps/ewifi/ewifi.h`](../../apps/ewifi/ewifi.h) |
| eRemote | Learning state `eremote_learn_state_t` (`LEARN_IDLE`, `LEARN_WAITING`, `LEARN_CAPTURING`, `LEARN_DONE`); `eremote_learn_store` returns `bool`; `eremote_ir_db_find` returns `NULL` when no row matches | [`apps/eremote/eremote.h`](../../apps/eremote/eremote.h) |
| Desktop main | Returns 1 if the eos SDL2 backend registration fails | [`port/sdl2/main_sdl2.c`](../../port/sdl2/main_sdl2.c) |
| Port build | CMake prints `Skipping eapps_port: <reason>` and returns without a target when SDL2 or `<eos/hal_extended.h>` is missing; `apps/ebot` prints `LVGL target unavailable - skipping ebot build` | [`port/CMakeLists.txt`](../../port/CMakeLists.txt), [`apps/ebot/CMakeLists.txt`](../../apps/ebot/CMakeLists.txt) |
| Android toolchain | `message(FATAL_ERROR ...)` when `ANDROID_NDK_HOME` is not set | [`cmake/android.cmake`](../../cmake/android.cmake) |
| C test harness | Assertion macros (`ASSERT_TRUE`, `ASSERT_EQ`, `ASSERT_STR_EQ`, `ASSERT_NOT_NULL_RETURN` and others) count passes and failures; `TEST_EXIT()` prints the totals and returns 1 if any failed | [`tests/eapps_test.h`](../../tests/eapps_test.h) |
| Storefront | A failed or non-OK fetch of `data/apps.json` logs `Failed to load apps:` to the console and shows "Failed to load app catalog. Check console for details." | [`js/marketplace.js`](../../js/marketplace.js) `init()` |
| Per-app release | `parse-tag` stops with `::error::tag ... is not a bare x.y.z` (issue #81 cited in the workflow) | [`.github/workflows/release-app.yml`](../../.github/workflows/release-app.yml) |
| Suite release | A release whose tag already exists stops the job with `::error::` ("Do not overwrite previous releases") | [`.github/workflows/release.yml`](../../.github/workflows/release.yml) |

```mermaid
flowchart LR
  subgraph CODES["Error signals by layer"]
    cat["Catalog: violation list, exit 0 or 1"]
    lib["Core C: bool, NULL, -1, enum"]
    app["Apps: 0 or -1 (eBot), bool and state enums (eWiFi, eRemote)"]
    build["Build: CMake status skip or FATAL_ERROR"]
    wf["Workflows: ::error::, exit code, continue-on-error"]
  end
  cat --> ci["ci.yml job result"]
  lib --> tests["ctest exit codes"]
  app --> tests
  tests --> ci
  build --> ci
  wf --> ci
  ci -.->|"target: EC17 codes and EC06 typed results"| typed["Typed result per target, operation and artifact"]
```

## Timeouts and retries

- eBot stores `timeout_ms = 30000` in its client state ([`apps/ebot/ebot.c`](../../apps/ebot/ebot.c) `ebot_state_init`); how the value is applied is not verified here.
- The core HTTP interface ([`core/network/include/eapps/http.h`](../../core/network/include/eapps/http.h)) takes no timeout or retry argument.
- eWiFi auto-connect has a reconnect path (`ewifi_ac_reconnect`, `ewifi_ac_tick`, state `EWIFI_AC_RECONNECTING`) ([`apps/ewifi/ewifi.h`](../../apps/ewifi/ewifi.h)).
- `ci.yml` `js-ts-lane` falls back through `pnpm install --frozen-lockfile || pnpm install || npm ci || npm install` for folders that have a build script ([`.github/workflows/ci.yml`](../../.github/workflows/ci.yml)).
- `ci.yml` uses `concurrency` with `cancel-in-progress: true` (a superseded run is cancelled, not failed); `release.yml` uses `cancel-in-progress: false`.
- No workflow sets `timeout-minutes` (`grep -c timeout-minutes .github/workflows/*.yml` is 0 for every file), so GitHub's default job limit applies.
- No other retry policy is defined in this repository.

## Pass, fail and not run

ADR-208 requires typed results where a timeout, a skip or a stub is never a pass. Current behaviour against that rule:

| Situation | What CI reports today | ADR-208 reading |
| --- | --- | --- |
| eos headers absent, port layer skipped | Status message `Skipping eapps_port` inside a green `build` job (run 49475229319) | Not run for the port layer and `eapps_suite`; reported as part of a pass |
| Web, extension or desktop folder without a build script | `::notice::... has no build script; skipping` inside a green `js-ts-lane` job | Not run; reported as part of a pass |
| Web-app tests without Node | The test files skip themselves when `node` is not found ([`tests/test_snake_web.py`](../../tests/test_snake_web.py)) | Not run; `ci.yml` installs Node 20 first, so they run in CI |
| eWiFi scan and eRemote learning | Unit tests run against fixed tables and a synthetic pulse train (`ewifi_engine_init`, `eremote_learn_simulate_capture`) | Tests of a model; not evidence about a radio or IR hardware path (EI28) |
| `run_all_tests.py` functional suite | Three tests that assert `True` ([`tests/functional/test_functional_e2e.py`](../../tests/functional/test_functional_e2e.py)); the runner sets the unit result to `True` without running it and prints a fixed "100% COVERAGE ACHIEVED" line ([`run_all_tests.py`](../../run_all_tests.py)) | Stub; cannot fail on product behaviour; the coverage line is not a measurement (the README says so) |
| `run_all_tests.py` simulation suite | Tests that check local constants ([`tests/simulation/test_emulation_simulation.py`](../../tests/simulation/test_emulation_simulation.py)); no simulator is invoked | Stub; not simulation or HIL evidence |
| C files not registered as tests | `tests/test_emulation_simulation.c`, `tests/test_performance_benchmarks.c` are not in [`tests/CMakeLists.txt`](../../tests/CMakeLists.txt) | Not run |
| Stub-tree scripts | [`scripts/create_stubs.py`](../../scripts/create_stubs.py) and two siblings write placeholder files so [`tests/test_merge_validation.py`](../../tests/test_merge_validation.py) can find them | Stub; the merge checks are not run in CI |
| Per-app release, desktop apps | `build-desktop` job runs `echo "Building ..."` ([`release-app.yml`](../../.github/workflows/release-app.yml)) | Stub; not a build |
| Per-app release, release creation | `create-release` attaches no files (`files:` is commented out); `update-catalog` then records the version in `data/apps.json` | The catalog version is not bound to a built artifact or to typed evidence |
| Flutter tests in `build-mobile.yml` | `flutter test --coverage \|\| true` against one-line test files in [`service-apps/test/`](../../service-apps/test) ([`build-mobile.yml`](../../.github/workflows/build-mobile.yml)) | Masked and placeholder; never a fail |
| Cross-repository notification | Each dispatch step has `continue-on-error: true` ([`cross-repo-dispatch.yml`](../../.github/workflows/cross-repo-dispatch.yml)) | Advisory step; failure is hidden |
| Suite release | [`release.yml`](../../.github/workflows/release.yml) has five steps whose command ends in `\|\| true` | EI18 requires required jobs without `\|\| true` |
| Structure and merge checks | [`README.md`](../../README.md) says `tests/test_web_apps.py`, `tests/test_browser_extensions.py` and `tests/test_native_apps.py` report failures and `tests/test_merge_validation.py` is out of date (34 of 94 checks fail or error); `ci.yml` does not run them | Known failing; kept out of the green lane, but not reported as "fail" anywhere |

The repository's own [`VERIFY.md`](../../VERIFY.md) defines `PASS`, `FAIL`, `NOT RUN` and `UNKNOWN` for contributors; CI does not emit those states.

## Recovery and rollback

- **Catalog**: `data/apps.json` is version-controlled; a bad entry is reverted with a commit, and `deploy-marketplace.yml` redeploys Pages on the next push touching `data/`. Because three workflows deploy to the same Pages site, the site shows whichever deployment ran last.
- **Releases**: `release.yml` refuses to overwrite an existing release tag. There is no documented rollback for per-app releases or for catalog versions written by `release-app.yml`.
- **Native apps**: lifecycle `deinit` releases app state on exit (per [`docs/architecture.md`](../architecture.md) "App Exit"; the launcher that calls it is not present, see [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md)).
- **App updates on a device**: not defined. [`docs/wasm-runtime-integration.md`](../wasm-runtime-integration.md) proposes keeping the last known good package until a new one passes its health check; this is not implemented and the design does not place an app update path (EI32; baseline update states in `baseline/diagrams/05-update.mmd` cover firmware).

## Logging

- Native mains log progress with `printf` and errors with `fprintf(stderr, ...)` ([`port/sdl2/main_sdl2.c`](../../port/sdl2/main_sdl2.c)).
- LVGL logging is on at warning level through `printf` (`LV_USE_LOG 1`, `LV_LOG_LEVEL_WARN`, `LV_LOG_PRINTF 1` in [`extern/lv_conf.h`](../../extern/lv_conf.h)).
- The storefront logs with `console.error` ([`js/marketplace.js`](../../js/marketplace.js)).
- Workflows use GitHub annotations (`::error::`, `::notice::`).
- No structured log format and no EC17 status or error codes are used.

```mermaid
flowchart TD
  job["CI or release job"] --> q{"Step outcome"}
  q -->|"command succeeded"| pass["Counted as pass"]
  q -->|"command failed"| fail["Job fails"]
  q -->|"skipped by CMake or notice"| pass
  q -->|"stub step (echo, assertTrue, placeholder test)"| pass
  q -->|"masked (continue-on-error, or true)"| pass
  pass -.->|"target (ADR-208): skip, stub and masked map to not run or fail"| typed["Typed result per target, operation and artifact"]
```

## Current state

Components fail explicitly where they are implemented (validator, registry, expression parser, eBot, storefront, tag parsing). The HTTP API returns an explicit error rather than a fake success. In CI and release, several not-run, stub and masked outcomes appear inside passing jobs, as listed above.

## Target state (v10.2.1)

- Test and release outcomes are typed per exact target, operation and artifact; skip, timeout, unavailable and stub results are never a pass (ADR-208; EC06 negative tests: "Skip, timeout, unavailable, incomplete"; EI28).
- Required jobs carry no `continue-on-error` or `|| true` (EI18).
- A catalog version is recorded only for an artifact that passed its build and release (EI21, EI32; ADR-205).
- Runtime components use namespaced EC17 status and error codes once the contract exists (EI02 defines EC17); for eApps this covers the core libraries and the apps that call eSec, eDB or eAI services.

## Gaps

| Gap | Evidence | Tracked by |
| --- | --- | --- |
| Not-run outcomes reported inside passing CI jobs | Run 49475229319 (`Skipping eapps_port`); `js-ts-lane` notices in [`ci.yml`](../../.github/workflows/ci.yml) | [eApps#106](https://github.com/embeddedos-org/eApps/issues/106), EI28 |
| Placeholder test suites, unregistered C tests and a fixed coverage line | [`tests/functional/test_functional_e2e.py`](../../tests/functional/test_functional_e2e.py), [`tests/simulation/test_emulation_simulation.py`](../../tests/simulation/test_emulation_simulation.py), [`run_all_tests.py`](../../run_all_tests.py) | [eApps#106](https://github.com/embeddedos-org/eApps/issues/106), EI28 |
| Per-app release: desktop build is an echo stub, and the release and catalog version are not bound to a built artifact or evidence | [`release-app.yml`](../../.github/workflows/release-app.yml) jobs `build-desktop`, `create-release`, `update-catalog` | [eApps#105](https://github.com/embeddedos-org/eApps/issues/105) |
| Masked steps in workflows | [`release.yml`](../../.github/workflows/release.yml) (`\|\| true`); [`build-mobile.yml`](../../.github/workflows/build-mobile.yml) (`flutter test ... \|\| true`); [`cross-repo-dispatch.yml`](../../.github/workflows/cross-repo-dispatch.yml), [`nightly.yml`](../../.github/workflows/nightly.yml), [`weekly.yml`](../../.github/workflows/weekly.yml) (`continue-on-error`) | EI18 |
| eApps runtime components use component-local error conventions; adoption of EC17 by applications is not assigned to any backlog item | Per-component conventions above; `contract-index.csv` EC17 producer "all runtime components" | tracked in [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| No app-package rollback or recovery path is defined | `baseline/diagrams/05-update.mmd` covers firmware; EI32 acceptance criteria | EI32 |
