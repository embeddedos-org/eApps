# eApps: Component design

- Status: Proposed
- Last verified against: master at 0cb927e
- Organisation design: EoS v10.2.1 (`.github/docs/ecosystem/`)

This file describes every top-level subsystem of eApps at 0cb927e (architecture template rule 9). Subsystems were listed with `git ls-files` (1389 tracked files at the head of this branch, of which 8 are this set). The coverage table at the end of the [README document index](README.md#subsystem-coverage) maps each subsystem to the subsection below.

## Component table

Owners are the review teams named in [`CODEOWNERS`](../../CODEOWNERS). Whether those teams exist and who is in them is not verified here; named owners and backups per repository are open decision OD-7. "Default" means the catch-all rule `* @embeddedos-org/eapps-maintainers`.

| Component | Path | Responsibility | Owner (CODEOWNERS) |
| --- | --- | --- | --- |
| Catalog data | [`data/`](../../data) | Application catalog `apps.json` (12 categories, 124 entries); `platform-matrix.json` (empty) | Default |
| Catalog schemas | [`schemas/`](../../schemas) | JSON Schema for the catalog; AI capability vocabulary | Default |
| Catalog and release scripts | [`scripts/`](../../scripts) | Validator, generator, release-URL rewriters, stub-tree creators, installer build script | Default |
| Storefront | [`index.html`](../../index.html), [`css/`](../../css), [`js/`](../../js), [`assets/`](../../assets), [`icons/`](../../icons) | Static page that renders the catalog | Default |
| Core common | [`core/common/`](../../core/common) | App registry, shared types, version, expression parser, math, string and date utilities | `eapps-core` |
| Core UI | [`core/ui/`](../../core/ui) | Theme, widgets, canvas, 2D game engine, TV layout on LVGL | `eapps-core` |
| Core storage | [`core/storage/`](../../core/storage) | Per-app key/value preferences in `<app_id>.ini` | `eapps-core` |
| Core network | [`core/network/`](../../core/network) | HTTP interface; platform files are unimplemented | `eapps-core`, `eapps-security` |
| Core platform | [`core/platform/`](../../core/platform) | Clipboard, system information, keep-awake, process launch per platform | `eapps-core` |
| Ports | [`port/`](../../port) | LVGL display, input and `main` per platform (SDL2, EoS, web, Android, iOS, TV) | `eapps-platform`; EoS port also `eos-core` |
| Toolchains | [`cmake/`](../../cmake) | CMake toolchain files and a cppcheck helper | `eapps-infra` |
| LVGL configuration | [`extern/`](../../extern) | `lv_conf.h` and a forwarding `lvgl.h`; submodule declared in [`.gitmodules`](../../.gitmodules) | Default |
| eWiFi | [`apps/ewifi/`](../../apps/ewifi) | Wi-Fi scanning model, channel analysis, assessment, saved networks, auto-connect | `eapps-apps` |
| eRemote | [`apps/eremote/`](../../apps/eremote) | IR, BLE and Wi-Fi remote-control model: protocols, code database, learning, scenes, schedules | `eapps-apps` |
| eBot | [`apps/ebot/`](../../apps/ebot) | Chat client for an eAI eBot server, with GUI and CLI front ends | `eapps-apps` |
| Small app screens and suite | [`apps/`](../../apps) (43 other folders) | One LVGL screen per app, `<app>_info` and `<app>_lifecycle`; suite screen | `eapps-apps`; eight folders (`essh`, `evnc`, `etunnel`, `evpn`, `eguard`, `eweb`, `eftp`, `echat`) have a later rule that names only `eapps-security`, which replaces `eapps-apps` for them |
| Kotlin Compose sources | [`apps/eguard/`](../../apps/eguard), [`apps/esession/`](../../apps/esession), [`apps/etimer/`](../../apps/etimer), [`apps/eviewer/`](../../apps/eviewer) | Compose Multiplatform screens with Gradle module files | `eapps-apps`; `apps/eguard/` `eapps-security` |
| Tests | [`tests/`](../../tests), [`run_all_tests.py`](../../run_all_tests.py) | C unit tests, Python catalog and web-app tests, placeholder suites | Default |
| Mobile apps | [`mobile-apps/`](../../mobile-apps) | 36 Flutter projects, including the eServiceApps super-app | Default |
| Service backend | [`service-apps/`](../../service-apps) | Flutter project and Firebase project files for the service apps | Default |
| Web apps | [`web-apps/`](../../web-apps) | 33 single-page progressive web apps | Default |
| Browser extensions | [`browser-extensions/`](../../browser-extensions) | 20 Manifest V3 extension scaffolds | Default |
| eOffice integration extensions | [`extensions/`](../../extensions) | 10 eOffice integration folders (browser, GitHub, Google Workspace, JetBrains, Obsidian, Office 365, Raycast, Safari, Slack, VS Code) | Default |
| IDE plugins | [`dev-tools/`](../../dev-tools) | 14 VS Code and JetBrains plugin scaffolds | Default |
| CLI tools | [`cli-tools/`](../../cli-tools) | 22 command-line tool scaffolds (14 Python, 8 Node) | Default |
| Enterprise deployment templates | [`enterprise/`](../../enterprise) | 12 Docker, Helm and deployment-guide sets | Default |
| Shared JavaScript | [`shared/`](../../shared) | API client, login helper and utilities | Default |
| Desktop apps (copies) | [`desktop-apps/`](../../desktop-apps) | Copies of eDB, eBrowser and eOffice | Default |
| Extension update manifests | [`updates/`](../../updates) | Chrome and Firefox auto-update manifests | Default |
| Prebuilt files | [`dist/`](../../dist) | Two eOffice packages and 13 image README placeholders | Default |
| Installer resources | [`installer/`](../../installer) | Linux desktop entry and macOS `Info.plist` template | Default |
| Workflows and templates | [`.github/`](../../.github) | 31 workflow files, CodeQL configuration, issue and PR templates | `eapps-infra` |
| Documentation collection | [`docs/`](../../docs) | Design notes, guides, book, wiki pages, project site, this set | Default (`docs/` rule) |
| Promo video | [`promo/`](../../promo) | Manim scene and text-to-speech script for the release video | Default |
| Agent and contributor guidance | [`.ai/`](../../.ai), [`AGENTS.md`](../../AGENTS.md), [`CLAUDE.md`](../../CLAUDE.md) and root guides | Role prompts and working rules for contributors and coding agents | Default |
| Repository governance files | [`README.md`](../../README.md), [`SECURITY.md`](../../SECURITY.md), [`CODEOWNERS`](../../CODEOWNERS), [`LICENSE`](../../LICENSE) and others | Project description, policies, licence, tool configuration | Default; `SECURITY.md` `eapps-security` |

## Public interfaces

| Interface | Defined in | Consumers at 0cb927e |
| --- | --- | --- |
| Catalog format (`meta`, `categories`, `apps[]`) | [`schemas/app-metadata.schema.json`](../../schemas/app-metadata.schema.json) | Storefront, validator, [`release-app.yml`](../../.github/workflows/release-app.yml). No organisation contract (EC) covers it |
| Validator CLI `python3 scripts/validate_apps.py [apps.json] [registry.json]` and function `validate(data, registry)` | [`scripts/validate_apps.py`](../../scripts/validate_apps.py) | `ci.yml` job `validate-apps`; [`tests/test_app_metadata.py`](../../tests/test_app_metadata.py) |
| App descriptor `eapps_app_info_t` and lifecycle `eapps_app_lifecycle_t` (`init`, `deinit`, `on_show`, `on_hide`) | [`core/common/include/eapps/types.h`](../../core/common/include/eapps/types.h) | Every app folder, for example [`apps/snake/snake.h`](../../apps/snake/snake.h) |
| App registry (`eapps_registry_init`, `_deinit`, `_register`, `_find`, `_search`, `_list_by_category`, `_get_lifecycle`, `_count`, `_get_all`) | [`core/common/include/eapps/registry.h`](../../core/common/include/eapps/registry.h) | [`port/eos/main_eos.c`](../../port/eos/main_eos.c) and [`port/web/main_web.c`](../../port/web/main_web.c) call `eapps_registry_init`; only [`tests/test_registry.c`](../../tests/test_registry.c) registers apps |
| Umbrella header `eapps_core.h` (types, registry, theme, widgets) | [`core/common/include/eapps_core.h`](../../core/common/include/eapps_core.h) | All app folders |
| Preferences (`eapps_prefs_init`, `_get_*`, `_set_*`, `_save`, `_deinit`) | [`core/storage/include/eapps/prefs.h`](../../core/storage/include/eapps/prefs.h) | [`tests/test_prefs.c`](../../tests/test_prefs.c) only |
| HTTP (`eapps_http_get`, `_post`, `_download`, `_response_free`) | [`core/network/include/eapps/http.h`](../../core/network/include/eapps/http.h) | No caller (`git grep eapps_http_` in `apps/`, `port/` and `tests/` finds none) |
| Platform (`eapps_clipboard_get`, `_set`, `eapps_sysinfo_hostname`, `_os`, `_cpu_count`, `eapps_keepawake_enable`, `_disable`, `eapps_process_launch`) | [`core/platform/include/eapps/platform.h`](../../core/platform/include/eapps/platform.h) | No caller in `apps/`, `port/` or `tests/` |
| Port entry `eapps_suite_init()` | Declared `extern` in [`port/sdl2/main_sdl2.c`](../../port/sdl2/main_sdl2.c), [`port/android/main_android.c`](../../port/android/main_android.c), [`port/ios/main_ios.c`](../../port/ios/main_ios.c), [`port/tv/main_tv.c`](../../port/tv/main_tv.c) | No definition found with `git grep` |
| eos HAL calls (`eos_backend_sdl2_register`, `eos_display_init`, `_flush`, `_draw_bitmap`, `_deinit`, `eos_touch_init`, `_read`, `_deinit`, `eos_hal_init`, `eos_task_create`, `eos_task_delay`) | eos repository header `<eos/hal_extended.h>`, located through `EAPPS_EOS_ROOT` in [`port/CMakeLists.txt`](../../port/CMakeLists.txt) | [`port/sdl2/`](../../port/sdl2), [`port/eos/`](../../port/eos). No contract index row lists eApps as an eos HAL consumer |
| eBot client (`ebot_state_init`, `ebot_send_message`, `ebot_complete`, `ebot_fetch_status`, `_models`, `_tools`, `ebot_reset_session`, `ebot_cli_main`) to server endpoints `/v1/chat`, `/v1/complete`, `/v1/status`, `/v1/models`, `/v1/tools`, `/v1/reset` | [`apps/ebot/ebot.h`](../../apps/ebot/ebot.h), [`apps/ebot/ebot.c`](../../apps/ebot/ebot.c) | [`tests/test_ebot.c`](../../tests/test_ebot.c) against a loopback server. No contract index row covers this API |
| Storefront data URL `data/apps.json` | [`js/marketplace.js`](../../js/marketplace.js) `DATA_URL` | Browsers loading the Pages site |
| Extension update endpoints | [`updates/chrome-updates.xml`](../../updates/chrome-updates.xml), [`updates/firefox-updates.json`](../../updates/firefox-updates.json) | Browsers with the eOffice extension installed |

## Component diagram

Current state. Dashed edges are copies, unpinned references or links to code with no implementation behind it.

```mermaid
flowchart TB
  subgraph CAT["Catalog lane"]
    data["data/apps.json"]
    schemas["schemas/"]
    scripts["scripts/validate_apps.py"]
    store["index.html + js/marketplace.js"]
    schemas --> scripts
    data --> scripts
    data --> store
  end
  subgraph NAT["Native lane: C11 + LVGL"]
    apps["apps/: 46 static libraries"]
    common["core/common"]
    ui["core/ui"]
    storage["core/storage"]
    net["core/network (unimplemented)"]
    plat["core/platform"]
    port["port/: 6 ports"]
    apps --> ui
    ui --> common
    apps -.-> storage
    apps -.-> net
    port --> ui
    port --> plat
  end
  subgraph PLT["Per-platform lanes"]
    mob["mobile-apps/ (Flutter)"]
    svc["service-apps/ (Firebase files)"]
    web["web-apps/ (PWA)"]
    bext["browser-extensions/"]
    ext["extensions/ (eOffice integrations)"]
    dev["dev-tools/"]
    cli["cli-tools/"]
    ent["enterprise/"]
    shared["shared/js"]
  end
  copies["desktop-apps/: eDB, eBrowser, eOffice copies"]
  wf[".github/workflows/"]
  lvgl["LVGL"] --> ui
  eoshal["eos HAL headers (../eos)"] -.-> port
  wf --> data
  wf --> store
  mob -.-> svc
```

## Subsystems

### Catalog lane

```mermaid
flowchart LR
  reg["schemas/ai-capabilities.registry.json"] --> val["scripts/validate_apps.py validate()"]
  schema["schemas/app-metadata.schema.json"] -.->|"mirrored by hand"| val
  json["data/apps.json"] --> val
  val -->|"exit 0 or 1"| ci["ci.yml validate-apps"]
  gen["scripts/generate_apps_json.py"] -.->|"no longer reproduces (#83)"| json
  fix["scripts/update_release_formats.py, fix_remaining_zips.py"] -.->|"rewrite downloadUrl"| json
  rel["release-app.yml update-catalog"] -->|"sets version, meta.lastUpdated"| json
  json --> sf["js/marketplace.js init()"]
  sf --> page["index.html grid, filters, search"]
```

#### Catalog data (`data/`)

| Aspect | Detail |
| --- | --- |
| Path | [`data/apps.json`](../../data/apps.json), [`data/platform-matrix.json`](../../data/platform-matrix.json) |
| Responsibility | The list of applications, images and extensions that the storefront shows |
| Public interface | JSON object with `meta` (`total_apps` 124, `total_tests` 2883, `test_status`, `last_updated` and `lastUpdated` 2025-05-28, `version` 1.8.0), `categories` (12 ids: `browser-ext`, `ide-ext`, `mobile-android`, `mobile-ios`, `desktop`, `native`, `service`, `os-images`, `health`, `extensions`, `mobile`, `web`) and `apps` (124 entries) |
| Internal structure | Entries by category: `native` 45, `extensions` 30, `os-images` 13, `mobile-android` 9, `mobile-ios` 9, `health` 6, `desktop` 4, `service` 4, `mobile` 4. Three entries (`ebot`, `ebot-android`, `ebot-ios`) declare `ai_capabilities`. The six `health` entries name `repo` values `HealthKey-Ulta` and `HEALTH-BAND-Neuro`, which are not embeddedos-org repositories (`gh api repos/embeddedos-org/HealthKey-Ulta` and `.../HEALTH-BAND-Neuro` return 404). `platform-matrix.json` is 0 bytes |
| Dependencies | Schema and registry in [`schemas/`](../../schemas) |
| Tests | Validated in CI by [`scripts/validate_apps.py`](../../scripts/validate_apps.py) (job `validate-apps` in [`ci.yml`](../../.github/workflows/ci.yml)) |
| Design home | `architecture.md` eApps row ("optional application catalog"); register F03 and S2-27 (partial, see [README traceability](README.md#design-flow-traceability)) |

#### Catalog schemas (`schemas/`)

| Aspect | Detail |
| --- | --- |
| Path | [`schemas/app-metadata.schema.json`](../../schemas/app-metadata.schema.json), [`schemas/ai-capabilities.registry.json`](../../schemas/ai-capabilities.registry.json) |
| Responsibility | Define what a catalog entry may contain and which AI capability names exist |
| Public interface | Draft 2020-12 schema with `$id` `https://embeddedos.org/schemas/app-metadata.schema.json`; top level closed (`additionalProperties: false`), app entries open; required `id`, `name`, `category`; typed optional fields `description`, `platform`, `icon`, `repo`, `source`, `version` (`^[0-9]+\.[0-9]+\.[0-9]+$`), `releaseUrl`, `downloadUrl`, `tags`, `test_status` (`passing`, `failing`, `unknown`), `test_label`, `ai_capabilities` (dotted names mapped to `none`, `read`, `write` or `readwrite`). The registry defines eight names, each with a `default_access`: `camera_frames`, `mic_frames`, `speaker_frames`, `inference.local`, `inference.cloud`, `npu`, `location`, `contacts` |
| Internal structure | Two standalone JSON documents. No field for digest, signature, compatibility or licence exists |
| Dependencies | None at run time; the validator re-implements the schema rules in Python rather than loading the schema |
| Tests | [`tests/test_app_metadata.py`](../../tests/test_app_metadata.py) (29 `test_` methods, including registry negatives) |
| Design home | The catalog entry format has no EC row ([eApps#106](https://github.com/embeddedos-org/eApps/issues/106), EI29); the capability vocabulary feeds the permission flow in [`docs/ai-capability-permissions.md`](../ai-capability-permissions.md) |

#### Catalog and release scripts (`scripts/`)

| Aspect | Detail |
| --- | --- |
| Path | [`scripts/`](../../scripts) (9 files) |
| Responsibility | Check, generate and rewrite the catalog; create placeholder trees for merge tests; build installers |
| Public interface | `validate_apps.py` (`validate`, `load_registry`, `main`; regexes `APP_ID_RE`, `AI_CAP_RE`, `VERSION_RE`); `generate_apps_json.py` (`add(...)` helper that rebuilds a catalog); `update_release_formats.py` and `fix_remaining_zips.py` (rewrite `downloadUrl` to platform-specific asset names under `https://github.com/embeddedos-org/eApps/releases/download`); `check_formats.py` (prints download formats; path resolved from the script directory); `create_stubs.py`, `create_eosim_stubs.py`, `create_eostudio_stubs.py` (write placeholder files under `service-apps/` and `desktop-apps/` for [`tests/test_merge_validation.py`](../../tests/test_merge_validation.py)); `build-installers.sh [linux\|windows\|macos\|all]` (CMake configure, build and CPack) |
| Internal structure | Python 3 standard-library scripts and one shell script |
| Dependencies | Python 3 (CI uses 3.12); CMake and CPack for `build-installers.sh` |
| Tests | [`tests/test_app_metadata.py`](../../tests/test_app_metadata.py), [`tests/test_generate_apps_total.py`](../../tests/test_generate_apps_total.py), [`tests/test_check_formats_path.py`](../../tests/test_check_formats_path.py) |
| Design home | Catalog lane of eApps. The stub creators produce placeholder trees, which ADR-208 and EI28 do not accept as evidence |

#### Storefront (`index.html`, `css/`, `js/`, `assets/`, `icons/`)

| Aspect | Detail |
| --- | --- |
| Path | [`index.html`](../../index.html) (title "EoS Marketplace — eApps v1.8.0"), [`css/marketplace.css`](../../css/marketplace.css), [`js/marketplace.js`](../../js/marketplace.js), [`assets/`](../../assets) (favicon and 56 icons), [`icons/`](../../icons) (six HealthKey and HealthBand icons) |
| Responsibility | Render the catalog as a filterable, searchable grid with download links |
| Public interface | Page at the repository's GitHub Pages site; reads `data/apps.json` |
| Internal structure | One immediately invoked function in `marketplace.js`: constants `DATA_URL`, `CATEGORY_ICONS`, `PLATFORM_LABELS`; functions `init`, `renderStats`, `renderFilters`, `getFileExt`, `getDownloadUrl`, `renderCard`, `renderGrid`; listeners on the filter bar and the search input; started on `DOMContentLoaded` |
| Dependencies | Browser `fetch`; no third-party script |
| Tests | None found in [`tests/`](../../tests) |
| Design home | Diagram `diagrams/02` node "eApps, docs and portals: verified catalog" (partial). The design gives the public storefront no zone (see [SECURITY-ARCHITECTURE.md](SECURITY-ARCHITECTURE.md)) |

### Native lane (C11 and LVGL)

The native lane is built by [`CMakeLists.txt`](../../CMakeLists.txt) (project `eapps` 2.1.0, C11). Each core library is a static target; each app is a static library that links `eapps_ui`.

```mermaid
flowchart TB
  root["CMakeLists.txt: options EAPPS_BUILD_*"] --> lv["lvgl target: extern/lvgl or FetchContent release/v9.2"]
  root --> c1["eapps_common"]
  root --> c2["eapps_ui"]
  root --> c3["eapps_storage"]
  root --> c4["eapps_network"]
  root --> c5["eapps_platform"]
  root --> pt["port/CMakeLists.txt: eapps_port, skipped without eos HAL or SDL2"]
  root --> ap["apps/*: one static library per folder"]
  root --> ts["tests/CMakeLists.txt when BUILD_TESTING"]
  c2 --> c1
  c2 --> lv
  c3 --> c1
  c4 --> c1
  c5 --> c1
  ap --> c2
  pt --> c2
  pt --> c5
  ts --> c1
  ts --> c2
  ts --> c3
```

#### Core common (`core/common/`)

| Aspect | Detail |
| --- | --- |
| Path | [`core/common/`](../../core/common), target `eapps_common` in [`core/common/CMakeLists.txt`](../../core/common/CMakeLists.txt) |
| Responsibility | Types shared by every app; an in-memory app registry; pure utility functions |
| Public interface | [`types.h`](../../core/common/include/eapps/types.h): `eapps_category_t` (nine categories), `eapps_platform_t`, `eapps_app_info_t`, `eapps_app_lifecycle_t`, limits `EAPPS_MAX_APPS` 64 and `EAPPS_MAX_NAME` 64. [`registry.h`](../../core/common/include/eapps/registry.h): functions in the interface table. [`expr_parser.h`](../../core/common/include/eapps/expr_parser.h): `eapps_expr_eval` with error enum `eapps_expr_error_t` and memory functions. [`math_utils.h`](../../core/common/include/eapps/math_utils.h), [`string_utils.h`](../../core/common/include/eapps/string_utils.h) (`eapps_hexdump`, `eapps_base64_encode`, `_decode`, case helpers), [`date_utils.h`](../../core/common/include/eapps/date_utils.h). [`version.h`](../../core/common/include/eapps/version.h): `EAPPS_VERSION` "2.0.0", `EAPPS_TOTAL_APPS` 38 |
| Internal structure | Five C files: [`registry.c`](../../core/common/src/registry.c) (static array, linear search, case-insensitive substring search), `math_utils.c`, `string_utils.c`, `date_utils.c`, `expr_parser.c` |
| Dependencies | C standard library; `libm` outside MSVC |
| Tests | [`test_registry.c`](../../tests/test_registry.c), [`test_expr_parser.c`](../../tests/test_expr_parser.c), [`test_math_utils.c`](../../tests/test_math_utils.c), [`test_string_utils.c`](../../tests/test_string_utils.c), [`test_date_utils.c`](../../tests/test_date_utils.c) |
| Design home | Application-side code of an L10 repository; register G01 (application lifecycle) is partly reflected by the lifecycle struct |

#### Core UI (`core/ui/`)

| Aspect | Detail |
| --- | --- |
| Path | [`core/ui/`](../../core/ui), target `eapps_ui` |
| Responsibility | Common LVGL look and widgets for apps |
| Public interface | [`theme.h`](../../core/ui/include/eapps/theme.h) (`eapps_theme_init`, `_toggle`, `_is_dark`, `_get_palette`), [`widgets.h`](../../core/ui/include/eapps/widgets.h) (`eapps_card_create`, `eapps_button_create`, `eapps_dialog_create`, `eapps_scaffold_create`, `eapps_search_bar_create`, `eapps_grid_create`, `eapps_list_create` and others), [`canvas.h`](../../core/ui/include/eapps/canvas.h) (drawing tools with undo and redo), [`game_engine.h`](../../core/ui/include/eapps/game_engine.h) (`eapps_game_create`, `_tick`, `eapps_physics_step`, `eapps_aabb_overlap`, draw helpers), [`tv_layout.h`](../../core/ui/include/eapps/tv_layout.h) |
| Internal structure | `theme.c`, `widgets.c`, `canvas.c`, `game_engine.c` in the target; `tv_layout.c` is compiled only into `eapps_port` for TV builds ([`port/CMakeLists.txt`](../../port/CMakeLists.txt)) |
| Dependencies | `eapps_common`, `lvgl`, `libm` |
| Tests | [`test_game_engine.c`](../../tests/test_game_engine.c). Of the app folders, only eWiFi, eRemote and eTrack call `eapps_*` UI functions; no app calls the canvas or the game engine |
| Design home | Application UI. The catalog cluster "Operator UX" and register V1037 name eApps, but this library holds no operator readiness, fault or approval view |

#### Core storage (`core/storage/`)

| Aspect | Detail |
| --- | --- |
| Path | [`core/storage/`](../../core/storage), target `eapps_storage` |
| Responsibility | Per-app preferences |
| Public interface | [`prefs.h`](../../core/storage/include/eapps/prefs.h): `eapps_prefs_init(app_id)`, `_get_string`, `_set_string`, `_get_int`, `_set_int`, `_get_bool`, `_set_bool`, `_save`, `_deinit` |
| Internal structure | [`prefs.c`](../../core/storage/src/prefs.c): fixed-size entry table; file `<app_id>.ini` (`key=value` lines) opened relative to the working directory |
| Dependencies | `eapps_common`; C standard I/O |
| Tests | [`test_prefs.c`](../../tests/test_prefs.c). No app calls the API |
| Design home | Local app state. Durable host storage is eDB's role (`architecture.md` ownership table); no design item asks apps to move preferences to eDB |

#### Core network (`core/network/`)

| Aspect | Detail |
| --- | --- |
| Path | [`core/network/`](../../core/network), target `eapps_network` |
| Responsibility | HTTP for apps (declared) |
| Public interface | [`http.h`](../../core/network/include/eapps/http.h): `eapps_http_get`, `eapps_http_post`, `eapps_http_download`, `eapps_http_response_free`, struct `eapps_http_response_t` |
| Internal structure | [`http.c`](../../core/network/src/http.c) (response free) plus one platform file chosen by CMake: [`http_posix.c`](../../core/network/src/http_posix.c) (EoS and Unix), [`http_win32.c`](../../core/network/src/http_win32.c) (links `winhttp`), [`http_web.c`](../../core/network/src/http_web.c). The platform functions return `-1` with `TODO` comments |
| Dependencies | `eapps_common` |
| Tests | None. eBot links `eapps_network` but uses its own socket code |
| Design home | Not placed. Networking is eNet's design role with implementation in `eos/net` (ADR-207 decision 3) |

#### Core platform (`core/platform/`)

| Aspect | Detail |
| --- | --- |
| Path | [`core/platform/`](../../core/platform), target `eapps_platform` |
| Responsibility | Small OS services for apps |
| Public interface | [`platform.h`](../../core/platform/include/eapps/platform.h): clipboard, system information, keep-awake and process launch functions |
| Internal structure | One source per platform, chosen in [`core/platform/CMakeLists.txt`](../../core/platform/CMakeLists.txt): `platform_eos.c`, `platform_android.c`, `platform_ios.c`, `platform_tv.c`, `platform_win32.c`, `platform_web.c`, `platform_linux.c` |
| Dependencies | `eapps_common` |
| Tests | None; no caller in `apps/`, `port/` or `tests/` |
| Design home | Application-side adapter; OS services belong to eos (L3, L5) |

#### Ports (`port/`)

```mermaid
flowchart LR
  sel{"port/CMakeLists.txt: EAPPS_PLATFORM_*"} -->|"SDL2"| sdl["port/sdl2: eos display HAL + SDL2"]
  sel -->|"EOS"| eos["port/eos: eos touch HAL, main skeleton"]
  sel -->|"WEB"| web["port/web: main_web.c, shell.html"]
  sel -->|"ANDROID"| and["port/android: android_main"]
  sel -->|"IOS"| ios["port/ios"]
  sel -->|"TV"| tv["port/tv: eapps_tv_init, _step, _deinit + tv_layout.c"]
  sdl --> chk{"eos/hal_extended.h and SDL2 found?"}
  eos --> chk2{"eos/hal_extended.h found?"}
  chk -->|"no"| skip["message: Skipping eapps_port"]
  chk2 -->|"no"| skip
  chk -->|"yes"| lib["eapps_port static library"]
  chk2 -->|"yes"| lib
  web --> lib
  and --> lib
  ios --> lib
  tv --> lib
```

| Aspect | Detail |
| --- | --- |
| Path | [`port/`](../../port) (20 files: [`port/CMakeLists.txt`](../../port/CMakeLists.txt) and 19 in six platform folders) |
| Responsibility | Connect LVGL to a display, an input device and a main loop on each platform |
| Public interface | Per port: `lv_port_disp_*`, `lv_port_indev_*` and a main function (`main` in SDL2, EoS and web; `android_main` in [`main_android.c`](../../port/android/main_android.c); `eapps_tv_init`, `eapps_tv_step`, `eapps_tv_deinit` in [`main_tv.c`](../../port/tv/main_tv.c)). Web page shell [`port/web/shell.html`](../../port/web/shell.html) |
| Internal structure | Selection on `EAPPS_PLATFORM_*` variables, which the root `CMakeLists.txt`, the toolchain files or the command line set (for example `-DEAPPS_PLATFORM_ANDROID=ON` in [`mobile-test.yml`](../../.github/workflows/mobile-test.yml)). SDL2 and EoS ports need `<eos/hal_extended.h>` found under `EAPPS_EOS_ROOT` (default `${CMAKE_SOURCE_DIR}/../eos`); otherwise the target is skipped with a status message. [`main_eos.c`](../../port/eos/main_eos.c) and [`main_web.c`](../../port/web/main_web.c) call `eapps_theme_init(false)` and `eapps_registry_init()` and keep LVGL start-up and the loop as comments; the SDL2, Android, iOS and TV mains call `eapps_suite_init()` |
| Dependencies | `eapps_ui`, `eapps_platform`, `lvgl`; SDL2 (desktop); eos HAL headers (SDL2 and EoS) |
| Tests | Not compiled in `ci.yml` (log line `Skipping eapps_port` in run 49475229319); [`mobile-test.yml`](../../.github/workflows/mobile-test.yml) cross-compiles Android, iOS and TV on a weekly schedule (last three runs failed, `gh run list --workflow mobile-test.yml`) |
| Design home | Consumer of the eos HAL (L2 to L3). The contract index lists eos and EoSim as EC04 consumers, not eApps; EI23 (HAL v2) does not list eApps as an affected caller |

#### Toolchains (`cmake/`)

| Aspect | Detail |
| --- | --- |
| Path | [`cmake/`](../../cmake) (8 files, 150 lines) |
| Responsibility | Cross-compilation settings per target |
| Public interface | `-DCMAKE_TOOLCHAIN_FILE=cmake/<file>`: [`eos.cmake`](../../cmake/eos.cmake) (`arm-none-eabi-` prefix by default, `EOS_TARGET_ARCH`, sets `EAPPS_PLATFORM_EOS`), [`emscripten.cmake`](../../cmake/emscripten.cmake), [`android.cmake`](../../cmake/android.cmake) (requires `ANDROID_NDK_HOME`, API 26, default ABI `arm64-v8a`), [`ios.cmake`](../../cmake/ios.cmake), [`tv_android.cmake`](../../cmake/tv_android.cmake), [`linux.cmake`](../../cmake/linux.cmake), [`windows.cmake`](../../cmake/windows.cmake); [`cppcheck.cmake`](../../cmake/cppcheck.cmake) helper |
| Internal structure | Plain CMake |
| Dependencies | Toolchains installed on the host |
| Tests | [`release-native.yml`](../../.github/workflows/release-native.yml) (manual) runs the EoS and Emscripten toolchains; not verified here |
| Design home | The Build/SDK/CI cluster belongs to ebuild; eApps builds outside ebuild adapters |

#### LVGL configuration (`extern/`)

| Aspect | Detail |
| --- | --- |
| Path | [`extern/lv_conf.h`](../../extern/lv_conf.h), [`extern/lvgl.h`](../../extern/lvgl.h); submodule `extern/lvgl` declared in [`.gitmodules`](../../.gitmodules) on branch `release/v9.1`, with no gitlink committed |
| Responsibility | LVGL build configuration |
| Public interface | `LV_CONF_PATH` set by [`CMakeLists.txt`](../../CMakeLists.txt); settings include `LV_COLOR_DEPTH` 16, `LV_MEM_SIZE` 64 KiB, `LV_USE_LOG` 1 at `LV_LOG_LEVEL_WARN`, `LV_TICK_CUSTOM` 1 |
| Internal structure | Headers only. Without the submodule, CMake fetches LVGL branch `release/v9.2` and strips `.S` sources |
| Dependencies | LVGL |
| Tests | Exercised by every native CI build |
| Design home | Upstream UI library (register G05 and V1011 assign display to upstream UI adapters) |

#### eWiFi (`apps/ewifi/`)

```mermaid
flowchart LR
  ui["ewifi.c: LVGL screens"] --> eng["ewifi_engine.c: scan model, channels, assessment, auto-connect, speed rank"]
  ui --> saved["Saved-network files: per-OS code paths (Windows, Linux, macOS)"]
  saved --> safe["ewifi_shellsafe.c: argument quoting helpers"]
  eng --> core["eapps_ui widgets and palette"]
```

| Aspect | Detail |
| --- | --- |
| Path | [`apps/ewifi/`](../../apps/ewifi) (five C files, 2362 lines) |
| Responsibility | Wi-Fi network view, analysis and saved-network management for the user's own device |
| Public interface | [`ewifi.h`](../../apps/ewifi/ewifi.h): limits such as `EWIFI_MAX_NETWORKS` 32; enums `ewifi_security_t`, `ewifi_standard_t`, `ewifi_band_t`, `ewifi_risk_t`, `ewifi_ac_state_t`; functions `ewifi_engine_init`, `ewifi_scan`, `ewifi_channel_analysis`, `ewifi_best_channel`, `ewifi_assess_network`, `ewifi_validate_network`, `ewifi_is_network_safe`, `ewifi_speed_test_simulate`, `ewifi_speed_rank_all`, `ewifi_switch_to_fastest`, `ewifi_smart_free_connect`, `ewifi_ac_*` (auto-connect state machine), saved-network functions, `ewifi_shell_quote_posix`, `ewifi_shell_arg_is_safe_win` |
| Internal structure | `ewifi_engine.c` fills scan results from a fixed in-memory table (`ewifi_engine_init`; the section comment reads "SIMULATED NETWORK SCANNER"); the saved-network files hold per-OS code paths selected with `_WIN32`, `__linux__` and `__APPLE__` (desktop macOS through `TARGET_OS_OSX`) |
| Dependencies | `eapps_ui`; host OS tools on desktop builds |
| Tests | [`test_ewifi.c`](../../tests/test_ewifi.c), [`test_ewifi_shellsafe.c`](../../tests/test_ewifi_shellsafe.c) (built when `EAPPS_BUILD_CONNECTIVITY` is on) |
| Design home | Optional L10 application in Z3. Network management is eos/net and eNet (register A02); eWiFi holds no device network authority in the design |

#### eRemote (`apps/eremote/`)

| Aspect | Detail |
| --- | --- |
| Path | [`apps/eremote/`](../../apps/eremote) (`eremote.c` 767 lines, `eremote_engine.c` 339 lines, [`README.md`](../../apps/eremote/README.md)) |
| Responsibility | Universal remote model for consumer devices: direct mode and hub mode over IR, BLE or Wi-Fi |
| Public interface | [`eremote.h`](../../apps/eremote/eremote.h): types `eremote_ir_proto_t`, `eremote_ir_code_t`, `eremote_device_t`, `eremote_scene_t`, `eremote_schedule_t`; connection flags `EREMOTE_CONN_IR`, `_BLE`, `_WIFI`; functions `eremote_ir_dispatch`, `eremote_ir_db_init`, `eremote_ir_db_find`, `eremote_learn_start`, `eremote_learn_simulate_capture`, `eremote_learn_store`, `eremote_dispatch_cmd`, `eremote_scenes_init`, `eremote_scene_get`, `eremote_schedules_init`, `eremote_schedule_get` |
| Internal structure | Static tables sized by `eremote.h` (code database of 16 slots with 6 filled at init, 16 device slots with 2 filled, 8 scene slots with 3 filled, 8 schedule slots with 2 filled); `eremote_ir_dispatch` writes the code into a text buffer; learning uses `eremote_learn_simulate_capture` |
| Dependencies | `eapps_ui` |
| Tests | [`test_eremote.c`](../../tests/test_eremote.c) |
| Design home | Optional L10 application in Z3. It addresses consumer devices outside EoS, not Z0 outputs; on an EoS device the forbidden flow F28 applies (see [SECURITY-ARCHITECTURE.md](SECURITY-ARCHITECTURE.md)) |

#### eBot (`apps/ebot/`)

| Aspect | Detail |
| --- | --- |
| Path | [`apps/ebot/`](../../apps/ebot) (`ebot.c` 674 lines) |
| Responsibility | Chat, completion, model list and tool list against a local eAI eBot server |
| Public interface | [`ebot.h`](../../apps/ebot/ebot.h): `EBOT_DEFAULT_HOST` `127.0.0.1`, `EBOT_DEFAULT_PORT` 8080; `ebot_state_t`; functions in the interface table; CLI entry `ebot_cli_main` with an interactive mode |
| Internal structure | HTTP requests over a TCP socket; requests `POST /v1/chat`, `POST /v1/complete`, `GET /v1/status`, `GET /v1/models`, `GET /v1/tools`, `POST /v1/reset`; LVGL callbacks `ebot_gui_send_cb`, `_reset_cb`, `_tools_cb`, `_models_cb` |
| Dependencies | `eapps_ui`, `eapps_network` (linked, not called); POSIX sockets. Built only when the `lvgl` target exists ([`apps/ebot/CMakeLists.txt`](../../apps/ebot/CMakeLists.txt)) |
| Tests | [`test_ebot.c`](../../tests/test_ebot.c) (Unix only) |
| Design home | Z3 application consuming eAI inference. No EC row covers the API (EI29, [eApps#106](https://github.com/embeddedos-org/eApps/issues/106)); the catalog declares `inference.local`, `inference.cloud` and `mic_frames` for it |

#### Small app screens and suite (`apps/*`)

| Aspect | Detail |
| --- | --- |
| Path | The 43 folders under [`apps/`](../../apps) other than eWiFi, eRemote and eBot. Build groups in [`CMakeLists.txt`](../../CMakeLists.txt): productivity 13 (`ecal`, `enote`, `econverter`, `ebuffer`, `efiles`, `ecleaner`, `eclock`, `etools`, `etimer`, `epdf`, `ezip`, `eviewer`, `esession`), media 5, games 11, connectivity 9 (with eRemote and eWiFi), security 4 (with eBot), web 1, system 2 (`ehmi`, `esettings`), and `suite` |
| Responsibility | One screen per app, registered through `<app>_info` and `<app>_lifecycle` |
| Public interface | For example [`apps/snake/snake.h`](../../apps/snake/snake.h): `extern const eapps_app_info_t snake_info; extern const eapps_app_lifecycle_t snake_lifecycle;` |
| Internal structure | 33 folders (including `suite`) hold a 36-line C file that creates a title, a status label and a button. eGuard (122 lines), eTrack (90), four games (Tetris, Snake, Dice, Minesweeper, 60 to 71 lines) and eTimer, eClock, eNote, eCal (55 to 66 lines) hold small screens. [`apps/suite/suite.c`](../../apps/suite/suite.c) is labelled "Office suite launcher" and registers no app. With `EAPPS_BUILD_STANDALONE=ON` each folder also builds `<app>_standalone` linked with `eapps_port` |
| Dependencies | `eapps_ui` (through `eapps_core.h`) |
| Tests | [`test_app_lifecycle.c`](../../tests/test_app_lifecycle.c) checks the descriptors of the enabled groups |
| Design home | Optional L10 applications in Z3. Register entries S2-41 (eChat), S2-42 (eMeet) and S2-48 (eSearch) name eApps; `apps/echat` and `apps/eweb` are 36-line screens |

#### Kotlin Compose sources (`apps/{eguard,esession,etimer,eviewer}/`)

| Aspect | Detail |
| --- | --- |
| Path | `build.gradle.kts` and `src/commonMain/kotlin/com/eos/eapps/apps/<app>/App.kt` in [`apps/eguard/`](../../apps/eguard), [`apps/esession/`](../../apps/esession), [`apps/etimer/`](../../apps/etimer), [`apps/eviewer/`](../../apps/eviewer) |
| Responsibility | Compose Multiplatform versions of four app screens |
| Public interface | `@Composable fun App()` per module; Gradle module applying plugin `compose-app-convention`, with dependencies `project(":core:common")` and `project(":core:ui")` |
| Internal structure | No Gradle root is tracked: `git ls-files` finds no `gradlew`, `settings.gradle*`, convention-plugin source or Gradle `core` module. [`docs/platform-guide.md`](../platform-guide.md) documents `./gradlew` commands and [`weekly.yml`](../../.github/workflows/weekly.yml) job `gradle-build` runs `./gradlew build`. The separate [`extensions/jetbrains/build.gradle.kts`](../../extensions/jetbrains/build.gradle.kts) uses plugin `org.jetbrains.intellij` 1.16.0 |
| Dependencies | Compose Multiplatform (no version pinned in the repository) |
| Tests | None |
| Design home | None. Not part of the CMake build and not named by the design |

#### Tests (`tests/`, `run_all_tests.py`)

| Aspect | Detail |
| --- | --- |
| Path | [`tests/`](../../tests) (34 files), [`run_all_tests.py`](../../run_all_tests.py), [`codecov.yml`](../../codecov.yml), [`.coveragerc`](../../.coveragerc) |
| Responsibility | Unit and regression tests for the native lane, the catalog and selected web apps |
| Public interface | `ctest` targets from [`tests/CMakeLists.txt`](../../tests/CMakeLists.txt): seven always (`test_expr_parser`, `test_math_utils`, `test_string_utils`, `test_date_utils`, `test_registry`, `test_game_engine`, `test_prefs`), three with the connectivity apps (`test_eremote`, `test_ewifi`, `test_ewifi_shellsafe`), `test_ebot` on Unix, and `test_app_lifecycle`. Harness macros in [`eapps_test.h`](../../tests/eapps_test.h) (`TEST_SUITE`, pass and failure counters). Python: `unittest` and `pytest` files; the web-app tests run each page's inline script in Node with a DOM stub and are skipped when Node is absent ([`tests/test_snake_web.py`](../../tests/test_snake_web.py)) |
| Internal structure | `test_emulation_simulation.c` and `test_performance_benchmarks.c` are present but not registered in `tests/CMakeLists.txt`. `run_all_tests.py` runs [`tests/functional/`](../../tests/functional), [`tests/performance/`](../../tests/performance) and [`tests/simulation/`](../../tests/simulation), sets the unit result to `True` without running it and prints a fixed success line |
| Dependencies | CMake, a C compiler, Python 3, `pytest`, Node.js |
| Run in CI | `ci.yml` runs the `ctest` set and ten Python files (`test_app_metadata.py`, `test_generate_apps_total.py`, `test_econverter_web.py`, `test_check_formats_path.py`, and the Snake, Minesweeper, eBlocks, eTimer, Tetris and ePaint web tests). Not run: `test_evirustower_web.py` (issue [#100](https://github.com/embeddedos-org/eApps/issues/100)), `test_web_apps.py`, `test_browser_extensions.py`, `test_native_apps.py`, `test_merge_validation.py` and the three `run_all_tests.py` suites |
| Design home | Stage 5 (verification) of the end-to-end flow; no EC06 receipt is produced |

### Per-platform lanes

```mermaid
flowchart LR
  subgraph MOB["mobile-apps/"]
    super["eserviceapps: eRide, eSocial, eTrack, eTravel, wallet, admin (6433 Dart lines)"]
    six["etrack, eride, ewallet, esocial, emaps, etravel"]
    tmpl["29 template apps (43-line main.dart)"]
  end
  fb["Firebase Auth, Firestore, Messaging, Storage"]
  super --> fb
  six --> fb
  svc["service-apps/ (one-line Dart files)"] -.-> fb
  bm["build-mobile.yml"] --> svc
  ra["release-app.yml build-mobile"] --> MOB
```

#### Mobile apps (`mobile-apps/`)

| Aspect | Detail |
| --- | --- |
| Path | [`mobile-apps/`](../../mobile-apps) (271 files, 36 projects, each with `pubspec.yaml` and `lib/main.dart`) |
| Responsibility | Flutter apps for Android and iOS |
| Public interface | Flutter entry `main()` per project. [`mobile-apps/eserviceapps/pubspec.yaml`](../../mobile-apps/eserviceapps/pubspec.yaml) names the app `eosuite` 0.1.0 ("modular Super App") with `flutter_riverpod`, `go_router`, `firebase_core`, `firebase_auth`, `cloud_firestore`, `firebase_messaging`, `firebase_storage`, `google_maps_flutter`, `geolocator` and others |
| Internal structure | `eserviceapps/lib/features/{admin,auth,eride,esocial,etrack,etravel,home,notifications,onboarding,settings,wallet}` with `models`, `providers`, `screens`, `services` and `widgets`. Six standalone apps (`etrack` 1625 Dart lines, `eride` 1023, `ewallet` 757, `esocial` 313, `emaps` 276, `etravel` 158) follow the same feature layout and each carries Firebase project files. These seven projects import shared modules from `lib/core/` (`core/theme/app_colors.dart`, `core/providers/auth_provider.dart`, `core/constants/app_constants.dart` and others: 123 import lines in `eserviceapps`, 55 in the six standalone apps), but no `lib/core/` file is tracked for any of them (`git ls-files mobile-apps/*/lib/core` is empty), so they cannot be built from the committed tree. The other 29 projects hold a 43-line `main.dart` and a `pubspec.yaml` (for example [`mobile-apps/dice/pubspec.yaml`](../../mobile-apps/dice/pubspec.yaml)). [`mobile-apps/README.md`](../../mobile-apps/README.md) records the Flutter apps as merged from eServiceApps, which is not an organisation repository today (`gh api repos/embeddedos-org/eServiceApps` returns 404) |
| Dependencies | Flutter SDK (`>=3.0.0 <4.0.0` or `>=3.2.0 <4.0.0`), caret-ranged pub packages, Firebase services |
| Tests | Two Dart tests in [`mobile-apps/eserviceapps/test/`](../../mobile-apps/eserviceapps/test); not run by `ci.yml` |
| Design home | None. The design places eApps as catalog and distribution (L10) and does not place cloud-backed service apps, their Firebase sign-in or their Firestore data |

#### Service backend (`service-apps/`)

| Aspect | Detail |
| --- | --- |
| Path | [`service-apps/`](../../service-apps) (68 files) |
| Responsibility | Firebase project files and a Flutter project named `eserviceapps` 1.9.0 |
| Public interface | [`firebase.json`](../../service-apps/firebase.json) (project `embeddedos-service`) and companion Firestore configuration files |
| Internal structure | [`pubspec.yaml`](../../service-apps/pubspec.yaml) has four lines and no dependencies; every Dart file under `lib/features/*` and `test/` is a one-line comment (for example [`service-apps/lib/features/auth/repository.dart`](../../service-apps/lib/features/auth/repository.dart)) |
| Dependencies | Firebase project (deployment not verified) |
| Tests | Seven one-line files in [`service-apps/test/`](../../service-apps/test); [`build-mobile.yml`](../../.github/workflows/build-mobile.yml) runs `flutter test --coverage \|\| true` and builds the APK from this folder |
| Design home | None (see mobile apps) |

#### Web apps (`web-apps/`)

| Aspect | Detail |
| --- | --- |
| Path | [`web-apps/`](../../web-apps) (33 folders, each `index.html` and `manifest.json`) |
| Responsibility | Browser versions of apps as progressive web apps |
| Public interface | Each `index.html` holds inline CSS and script; each `manifest.json` is a web app manifest with `start_url` `/` and `display` `standalone` ([`web-apps/snake/manifest.json`](../../web-apps/snake/manifest.json)) |
| Internal structure | 99 to 206 lines per folder; 18 folders are 158 lines each, while games and tools carry their own logic |
| Dependencies | Browser only |
| Tests | Eight Python files drive inline scripts in Node, seven of them in CI (see Tests); [`build-web-apps.yml`](../../.github/workflows/build-web-apps.yml) assembles the folders into a Pages site |
| Design home | Optional L10 applications |

#### Browser extensions (`browser-extensions/`)

| Aspect | Detail |
| --- | --- |
| Path | [`browser-extensions/`](../../browser-extensions) (20 folders, [`README.md`](../../browser-extensions/README.md)) |
| Responsibility | Browser add-on versions of 20 apps |
| Public interface | Manifest V3 `manifest.json` per folder (for example [`browser-extensions/ebot/manifest.json`](../../browser-extensions/ebot/manifest.json): permissions `activeTab` and `storage`; service worker `background.js`) |
| Internal structure | Manifest, one popup HTML file and three icons per folder; no `background.js` is tracked |
| Dependencies | Chromium-family browser |
| Tests | [`tests/test_browser_extensions.py`](../../tests/test_browser_extensions.py) exists and is not run in CI; `js-ts-lane` skips folders without a build script |
| Design home | Optional applications |

#### eOffice integration extensions (`extensions/`)

| Aspect | Detail |
| --- | --- |
| Path | [`extensions/`](../../extensions) (10 folders, 81 files) |
| Responsibility | eOffice integrations for third-party products |
| Public interface | Per folder `README.md` titled `eOffice <name> Extension`, `config.json`, `VERSION`, `build.sh`; Slack app manifest [`extensions/slack/manifest.yaml`](../../extensions/slack/manifest.yaml) ("eOffice for Slack"); VS Code entry [`extensions/vscode/src/extension.ts`](../../extensions/vscode/src/extension.ts) with an empty `activate` |
| Internal structure | Added by merge commit `6e8d178` ("unified marketplace — merge eOffice, EoStudio, EoSim, eServiceApps, eBrowser into eApps"); [`docs/marketplace-architecture.md`](../marketplace-architecture.md) lists eOffice as merged into `extensions/` |
| Dependencies | Vendor SDKs (not present) |
| Tests | None |
| Design home | Copies of eOffice-owned integrations. EI21 removes vendored copies, but `architecture.md` counts only the 182 `desktop-apps/` files. Enterprise connectors are the eSyncBridge-Agents and eOffice cluster and must meet the flow F26 constraints |

#### IDE plugins (`dev-tools/`)

| Aspect | Detail |
| --- | --- |
| Path | [`dev-tools/`](../../dev-tools) (14 tools, [`README.md`](../../dev-tools/README.md)) |
| Responsibility | VS Code and JetBrains plugin scaffolds named after apps |
| Public interface | `vscode/package.json` (for example `eos-ebot` 3.0.1, engine `^1.85.0`, one command), `vscode/src/extension.ts`, `jetbrains/plugin.xml` |
| Internal structure | Three files per tool |
| Dependencies | VS Code extension host, JetBrains platform |
| Tests | None |
| Design home | Not placed; developer entry points are EoStudio and ebuild in the design |

#### CLI tools (`cli-tools/`)

| Aspect | Detail |
| --- | --- |
| Path | [`cli-tools/`](../../cli-tools) (22 tools) |
| Responsibility | Command-line scaffolds named after apps |
| Public interface | Python tools: `pyproject.toml` (for example [`cli-tools/essh/pyproject.toml`](../../cli-tools/essh/pyproject.toml): `eos-essh` 3.0.1, `click>=8.1`, `rich>=13.0`, licence text "Apache-2.0", script `eos-essh`) and `cli.py` with a `click` group and a `status` command. Node tools: `package.json` with a `bin` entry and no tracked entry script (for example [`cli-tools/ebot/package.json`](../../cli-tools/ebot/package.json)) |
| Internal structure | 14 Python and 8 Node folders |
| Dependencies | Python 3.9 or newer, Node.js |
| Tests | None |
| Design home | Not placed |

#### Enterprise deployment templates (`enterprise/`)

| Aspect | Detail |
| --- | --- |
| Path | [`enterprise/`](../../enterprise) (12 sets: `ebot`, `echat`, `efiles`, `eguard`, `eremote`, `eserviceapps`, `essh`, `etrack`, `etunnel`, `evnc`, `evpn`, `ewifi`) |
| Responsibility | Container and Kubernetes templates for server-side versions of apps |
| Public interface | Per set: `docker/Dockerfile`, `docker/docker-compose.yml`, `helm/Chart.yaml`, `helm/values.yaml`, `docs/deployment-guide.md`. Example [`enterprise/essh/helm/values.yaml`](../../enterprise/essh/helm/values.yaml): image `embeddedos/essh` tag `enterprise-latest`, two replicas, port 8080 |
| Internal structure | Templates only; the server code they start (`server.js` in [`enterprise/essh/docker/Dockerfile`](../../enterprise/essh/docker/Dockerfile)) is not in the repository |
| Dependencies | Docker, Helm, container images not built here |
| Tests | None; [`build-enterprise.yml`](../../.github/workflows/build-enterprise.yml) builds images on dispatch (not verified) |
| Design home | Not placed. Register S2-45 (eCRM) and S2-46 (eERP) name "eApps enterprise integration"; no template covers them |

#### Shared JavaScript (`shared/`)

| Aspect | Detail |
| --- | --- |
| Path | [`shared/js/api.js`](../../shared/js/api.js), [`shared/js/auth.js`](../../shared/js/auth.js), [`shared/js/utils.js`](../../shared/js/utils.js), [`shared/README.md`](../../shared/README.md) |
| Responsibility | Helpers for web apps and extensions |
| Public interface | `EosApiClient` (`request`, `get`, `post`, `put`, `delete`), `EosAuth` (`login`, token get, set and clear in `localStorage`), utilities `debounce`, `throttle`, `formatBytes`, `formatDate`, `generateId`, `deepClone`, `isElectron`, `isBrowser`, `isMobile` |
| Internal structure | ES modules with default instances |
| Dependencies | Browser `fetch`, `localStorage` |
| Tests | None; outside the README, only [`tests/test_merge_validation.py`](../../tests/test_merge_validation.py) refers to `shared/js` |
| Design home | Identity is eSec's role; EI33 asks the design to place or retire this helper |

### Copied components

#### Desktop apps (`desktop-apps/`)

| Aspect | Detail |
| --- | --- |
| Path | [`desktop-apps/edb/`](../../desktop-apps/edb) (74 files), [`desktop-apps/ebrowser/`](../../desktop-apps/ebrowser) (87 files), [`desktop-apps/eoffice/`](../../desktop-apps/eoffice) (20 files), [`desktop-apps/README.md`](../../desktop-apps/README.md) |
| Responsibility | Desktop builds of components owned by eDB, eBrowser and eOffice |
| Public interface | eDB copy: Python package `edb` 3.0.1, `requires-python >=3.11` ([`pyproject.toml`](../../desktop-apps/edb/pyproject.toml)), with its own `Dockerfile`, `docker-compose.yml` and four workflow files that do not run from this location. eBrowser copy: C sources with `CMakeLists.txt`, `include/`, `src/`, `port/`, `ports/`, `tests/`. eOffice copy: pnpm workspace with `apps/*/package.json`, `desktop/`, `browser/`, `build.yaml` |
| Internal structure | Plain copies; [`desktop-apps/README.md`](../../desktop-apps/README.md) records origin by branch links and still lists absent `eostudio/` and `eosim/` |
| Dependencies | Those of each upstream component |
| Tests | Upstream tests are copied (for example 17 files under `desktop-apps/edb/tests/unit`); `ci.yml` `js-ts-lane` runs lint and build where a build script exists |
| Design home | ADR-203 forbids copied component trees; EI21 replaces them with pinned references |

### Distribution and packaging

#### Extension update manifests (`updates/`)

| Aspect | Detail |
| --- | --- |
| Path | [`updates/chrome-updates.xml`](../../updates/chrome-updates.xml), [`updates/firefox-updates.json`](../../updates/firefox-updates.json) |
| Responsibility | Auto-update pointers for the eOffice browser extension |
| Public interface | Chrome `gupdate` response (app id `eoffice-suite-embeddedos`, version 0.1.0) and Firefox `addons` map (`eoffice@embeddedos.org`, version 0.1.0, `strict_min_version` 109.0), both pointing at `releases/latest/download` URLs of this repository |
| Internal structure | Static files; [`build-browser-extensions.yml`](../../.github/workflows/build-browser-extensions.yml) has a job named `update-auto-update-manifest` |
| Dependencies | GitHub Releases |
| Tests | None |
| Design home | Application update path, which the design does not describe (EI32) |

#### Prebuilt files (`dist/`)

| Aspect | Detail |
| --- | --- |
| Path | [`dist/`](../../dist) (15 files) |
| Responsibility | Packages and image notes committed to the repository |
| Public interface | [`dist/eoffice-firefox-1.0.0.xpi`](../../dist/eoffice-firefox-1.0.0.xpi), [`dist/eoffice-vscode-1.0.0.vsix`](../../dist/eoffice-vscode-1.0.0.vsix); 13 README files for EoS, EoSim and server images, for example [`dist/eos-liveusb-README.txt`](../../dist/eos-liveusb-README.txt) ("This is a placeholder release") |
| Internal structure | Binary packages and text files |
| Dependencies | None |
| Tests | None |
| Design home | Images belong to eos, EoSim and embeddedos-stack; EI32 asks to remove them or reference them by pin |

#### Installer resources (`installer/`)

| Aspect | Detail |
| --- | --- |
| Path | [`installer/linux/eapps-suite.desktop`](../../installer/linux/eapps-suite.desktop), [`installer/macos/Info.plist.in`](../../installer/macos/Info.plist.in) |
| Responsibility | Desktop integration files for suite installers |
| Public interface | Freedesktop entry and macOS bundle template |
| Internal structure | Used with the CPack settings in [`CMakeLists.txt`](../../CMakeLists.txt) (NSIS, DragNDrop, DEB, RPM; components `suite_launcher`, `productivity`, `media`, `games`, `connectivity`, `security`, `web`) |
| Dependencies | CPack |
| Tests | [`release-suite-installers.yml`](../../.github/workflows/release-suite-installers.yml) (manual); no installer asset found on recent releases |
| Design home | Application packaging; the design names no installer owner (EI32) |

### Repository operations

#### Workflows and templates (`.github/`)

| Aspect | Detail |
| --- | --- |
| Path | [`.github/workflows/`](../../.github/workflows) (31 files), [`.github/codeql/codeql-config.yml`](../../.github/codeql/codeql-config.yml), [`.github/ISSUE_TEMPLATE/`](../../.github/ISSUE_TEMPLATE), [`.github/PULL_REQUEST_TEMPLATE.md`](../../.github/PULL_REQUEST_TEMPLATE.md), [`.github/BRANCH_PROTECTION.md`](../../.github/BRANCH_PROTECTION.md) |
| Responsibility | CI, builds, releases, Pages deployments, scheduled checks |
| Public interface | Jobs per workflow are listed in [EXECUTION-FLOW.md](EXECUTION-FLOW.md) |
| Internal structure | Four files have allowlisted names (`ci.yml`, `codeql.yml`, `scorecard.yml`, `release.yml`); the reusable `build-*.yml` files are called by `release-all.yml` |
| Dependencies | GitHub-hosted runners; third-party actions by version tag; `embeddedos-org/.github/.github/actions/install-eosim@master` |
| Tests | Not applicable |
| Design home | Build/SDK/CI cluster (.github); allowlist and approval gate per EI18 and [eApps#101](https://github.com/embeddedos-org/eApps/issues/101) |

#### Documentation collection (`docs/`)

| Aspect | Detail |
| --- | --- |
| Path | [`docs/`](../../docs) (28 files at 0cb927e, plus this set) |
| Responsibility | Design notes, guides, a long-form book, wiki pages and a project site |
| Public interface | Design notes: [`architecture.md`](../architecture.md), [`eapps-architecture.mmd`](../eapps-architecture.mmd), [`marketplace-architecture.md`](../marketplace-architecture.md), [`ai-capability-permissions.md`](../ai-capability-permissions.md), [`wasm-app-model-study.md`](../wasm-app-model-study.md), [`wasm-runtime-integration.md`](../wasm-runtime-integration.md). Guides: [`adding-apps.md`](../adding-apps.md), [`platform-guide.md`](../platform-guide.md), [`porting-guide.md`](../porting-guide.md). Book: [`docs/book/book.md`](../book/book.md), built to PDF by [`book-build.yml`](../../.github/workflows/book-build.yml). Wiki: [`docs/wiki/`](../wiki). Site: [`docs/site/index.html`](../site/index.html), deployed by [`deploy-pages.yml`](../../.github/workflows/deploy-pages.yml) |
| Internal structure | Each design note is reconciled with this set in the [README](README.md#repository-local-adrs-and-design-documents) |
| Dependencies | Pandoc 3.6.1 and LaTeX for the book |
| Tests | None |
| Design home | Long-form books are eBooks' role (`architecture.md` ownership table); the book here is not placed |

#### Promo video (`promo/`)

| Aspect | Detail |
| --- | --- |
| Path | [`promo/promo_scene.py`](../../promo/promo_scene.py), [`promo/generate_audio.py`](../../promo/generate_audio.py) |
| Responsibility | Render the release promo video |
| Public interface | Manim scene and an `edge_tts` narration script, run by [`video-build.yml`](../../.github/workflows/video-build.yml), which installs `manim==0.18.1`, `edge-tts` and `mutagen` and attaches the video to a release |
| Internal structure | Two Python scripts |
| Dependencies | Manim, edge-tts, mutagen |
| Tests | None |
| Design home | Not placed; outside every profile |

#### Agent and contributor guidance (`.ai/` and root guides)

| Aspect | Detail |
| --- | --- |
| Path | [`.ai/`](../../.ai) (ten role prompts: architect, backend, docs, frontend, performance, planner, release, reviewer, security, testing), [`AGENTS.md`](../../AGENTS.md), [`CLAUDE.md`](../../CLAUDE.md), [`ORCHESTRATION.md`](../../ORCHESTRATION.md), [`MODES.md`](../../MODES.md), [`QUALITY.md`](../../QUALITY.md), [`TESTING.md`](../../TESTING.md), [`VERIFY.md`](../../VERIFY.md), [`HANDOFF.md`](../../HANDOFF.md), [`MEMORY.md`](../../MEMORY.md), [`TASKS.md`](../../TASKS.md), [`llms.txt`](../../llms.txt), [`llms-full.txt`](../../llms-full.txt) |
| Responsibility | Working rules for human and agent contributors |
| Public interface | [`VERIFY.md`](../../VERIFY.md) defines the result states `PASS`, `FAIL`, `NOT RUN` and `UNKNOWN`; [`MEMORY.md`](../../MEMORY.md) has an empty decisions table |
| Internal structure | Markdown only |
| Dependencies | None |
| Tests | Not applicable |
| Design home | Register V1034 (engineering agents and release authority) belongs to EoStudio, .github and ebuild; these files carry no release authority |

#### Repository governance files

| Aspect | Detail |
| --- | --- |
| Path | [`README.md`](../../README.md), [`SECURITY.md`](../../SECURITY.md), [`SECURITY-STANDARDS.md`](../../SECURITY-STANDARDS.md), [`CODEOWNERS`](../../CODEOWNERS), [`CONTRIBUTING.md`](../../CONTRIBUTING.md), [`CODE_OF_CONDUCT.md`](../../CODE_OF_CONDUCT.md), [`LICENSE`](../../LICENSE), [`NOTICE`](../../NOTICE), [`CITATION.cff`](../../CITATION.cff), [`CHANGELOG.md`](../../CHANGELOG.md), [`.clang-format`](../../.clang-format), [`.clang-tidy`](../../.clang-tidy), [`.editorconfig`](../../.editorconfig), [`.gitattributes`](../../.gitattributes) |
| Responsibility | Project description, policies, licence and tool configuration |
| Public interface | MIT licence ([`LICENSE`](../../LICENSE)); private reporting through GitHub Security Advisories ([`SECURITY.md`](../../SECURITY.md)) |
| Internal structure | Text files |
| Dependencies | None |
| Tests | Not applicable |
| Design home | EI16 (claims) and EI35 (licence and version metadata) |

## Extension points

- **Add a native app**: follow [`docs/adding-apps.md`](../adding-apps.md); add the folder under [`apps/`](../../apps), an `add_subdirectory` line under the matching `EAPPS_BUILD_*` option in [`CMakeLists.txt`](../../CMakeLists.txt), and link it in [`apps/suite/CMakeLists.txt`](../../apps/suite/CMakeLists.txt). Step 5 of the guide ("`REG(<app_id>)` call in `apps/suite/suite.c`") has no counterpart in the current `suite.c`.
- **Add a catalog entry**: add an object to `apps[]` in [`data/apps.json`](../../data/apps.json); the validator enforces the rules listed in [ERROR-HANDLING.md](ERROR-HANDLING.md).
- **Add an AI capability name**: extend [`schemas/ai-capabilities.registry.json`](../../schemas/ai-capabilities.registry.json); names not in the registry fail validation.
- **Add a platform port**: add a toolchain file in [`cmake/`](../../cmake) and a port folder selected in [`port/CMakeLists.txt`](../../port/CMakeLists.txt) ([`docs/porting-guide.md`](../porting-guide.md)).
- **Build options**: `EAPPS_BUILD_PRODUCTIVITY`, `_MEDIA`, `_GAMES`, `_CONNECTIVITY`, `_SECURITY`, `_WEB`, `_SUITE` (default `ON`), `EAPPS_BUILD_STANDALONE` (default `OFF`), `EAPPS_EOS_ROOT` (path to an eos checkout).

## Current state

- The catalog lane is the most complete subsystem: schema, capability registry, validator with 29 unit tests and a storefront.
- The native lane builds five core libraries, LVGL and 46 app libraries. Three apps (eWiFi, eRemote, eBot) hold substantial code; eWiFi scanning and eRemote learning use simulated data ([`apps/ewifi/ewifi_engine.c`](../../apps/ewifi/ewifi_engine.c), `eremote_learn_simulate_capture` in [`apps/eremote/eremote.h`](../../apps/eremote/eremote.h)).
- The launcher flow that [`docs/architecture.md`](../architecture.md) describes is not present: [`apps/suite/suite.c`](../../apps/suite/suite.c) registers no app, and `eapps_suite_init` has no definition.
- Of the per-platform lanes, the web apps hold working code and the Flutter service apps hold feature code whose shared `lib/core/` modules are not tracked; browser extensions, IDE plugins, CLI tools, enterprise templates and `service-apps/` are scaffolds.
- Copies of other organisation components sit in [`desktop-apps/`](../../desktop-apps) and [`extensions/`](../../extensions).

## Target state (v10.2.1)

- eApps components cover the catalog, the storefront and the optional applications; components owned elsewhere (eDB, eBrowser, eOffice, including the eOffice integrations) are consumed by pinned reference, not copied (EI21, ADR-203).
- Catalog entries gain digest, signature and compatibility fields, and the schema enforces them (EI21, EI32).
- Applications that need identity, storage or AI use eSec, eDB and eAI interfaces rather than local implementations (ADR-207 decisions 3 and 8; EI21 sets the rule for eOffice; EI33 covers the JavaScript login helper).
- Cross-repository interfaces used by apps (eBot HTTP API, eos HAL calls in the ports, the catalog entry) are recorded in the contract index or replaced by existing contracts (ADR-203 decision 2; EI29).
- The responsibilities the design gives eApps beyond the catalog (Operator UX cluster, register V1037, F03, S2-26, S2-27, the G01 distribution adapter, K05) are either implemented here with tests or moved to another owner by a design change (see [README traceability](README.md#design-flow-traceability)).

## Gaps

| Gap | Evidence | Tracked by |
| --- | --- | --- |
| Vendored components owned by eDB, eBrowser and eOffice | [`desktop-apps/edb/`](../../desktop-apps/edb), [`desktop-apps/ebrowser/`](../../desktop-apps/ebrowser), [`desktop-apps/eoffice/`](../../desktop-apps/eoffice) | EI21 |
| eOffice integration copies in `extensions/` are not counted in the design's vendored-copy record (182 files, `desktop-apps/` only) | [`extensions/`](../../extensions) README titles; merge commit `6e8d178`; `architecture.md` eApps row | tracked in [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| Launcher flow documented but not implemented; `eapps_suite_init` undefined; registry has no runtime caller | [`apps/suite/suite.c`](../../apps/suite/suite.c); `git grep eapps_suite_init` | [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| eWiFi scan and eRemote learning return simulated data | [`apps/ewifi/ewifi_engine.c`](../../apps/ewifi/ewifi_engine.c) `ewifi_engine_init`; `eremote_learn_simulate_capture` | EI28 |
| eBot uses an eAI HTTP API that no contract index row covers | [`apps/ebot/ebot.c`](../../apps/ebot/ebot.c) endpoints | [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) (EI29) |
| Ports call the eos display and touch HAL, but eApps is not listed as an EC04 consumer or as an EI23 (HAL v2) affected caller | [`port/sdl2/lv_port_disp_sdl2.c`](../../port/sdl2/lv_port_disp_sdl2.c), [`port/eos/lv_port_indev_eos.c`](../../port/eos/lv_port_indev_eos.c); `contract-index.csv` EC04; backlog EI23 | tracked in [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| Flutter service apps import `lib/core/` modules that are not tracked, so they cannot be built from the committed tree | `git grep "^import '.*core/" mobile-apps` (178 lines); `git ls-files mobile-apps/*/lib/core` (none) | tracked in [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| Kotlin Compose modules and the documented Gradle build have no Gradle root in the repository | `apps/{eguard,esession,etimer,eviewer}/build.gradle.kts`; [`docs/platform-guide.md`](../platform-guide.md); [`weekly.yml`](../../.github/workflows/weekly.yml) job `gradle-build` | tracked in [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| Flutter service apps, Firebase project files, enterprise templates and SaaS integration folders have no owner or zone in the design | [`mobile-apps/eserviceapps/pubspec.yaml`](../../mobile-apps/eserviceapps/pubspec.yaml), [`service-apps/firebase.json`](../../service-apps/firebase.json), [`enterprise/`](../../enterprise), [`extensions/slack/manifest.yaml`](../../extensions/slack/manifest.yaml) | tracked in [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| Shared JS login helper overlaps the eSec identity role | [`shared/js/auth.js`](../../shared/js/auth.js) | EI33 |
| Generator drifted from the catalog | [`scripts/generate_apps_json.py`](../../scripts/generate_apps_json.py) | [eApps#83](https://github.com/embeddedos-org/eApps/issues/83) |
| Stub-tree scripts create placeholder files for merge tests | [`scripts/create_stubs.py`](../../scripts/create_stubs.py), [`scripts/create_eosim_stubs.py`](../../scripts/create_eosim_stubs.py), [`scripts/create_eostudio_stubs.py`](../../scripts/create_eostudio_stubs.py) | EI28 |
| Named owners and backups not decided | [`CODEOWNERS`](../../CODEOWNERS) lists teams only; OD-7 | EI01 |
