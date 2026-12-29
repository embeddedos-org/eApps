# Changelog

## [Unreleased]

### Fixed
- eBot no longer reads past its request buffer when a message is long. The HTTP headers and the
  JSON body were formatted into one 8192-byte buffer, and `send()` was given snprintf's would-be
  length rather than what fit, so a message of about 8000 characters sent stack memory after the
  truncated request. The headers are now formatted alone and the body is sent from the caller's
  memory. The body is no longer limited to 8191 bytes either, so a long message reaches the
  server whole instead of cut off, and a request that cannot be sent completely now fails.
- eBot no longer waits forever for a server that stops reading or never answers. The 30-second
  `timeout_ms` of its state was set but not used; a send or a receive that makes no progress for
  that long now ends the request with an error. So does an answer that stops before its end; the
  part that had arrived was shown as the whole reply. An answer that is complete but too long for
  eBot (8 KB from the server, 2047 characters in the history) is still shown as far as it fits, and
  now ends with a note that it was cut off. A list of models or tools that does not fit is an error
  instead of a shorter list. The end of an answer sent in chunks (`Transfer-Encoding: chunked`) is
  recognised as well.
- A drag released off the canvas ends the stroke in the ePaint web app. The `mouseup` listener was
  on the canvas, which never sees a button released elsewhere on the page or outside the window, so
  `drawing` stayed set: moving the pointer back over the canvas with no button held went on drawing
  with the pen, or kept resizing the line, rectangle or circle being dragged. The listener is now on
  the window.
- Resizing the window no longer wipes the picture in the ePaint web app. `resize()` set the
  canvas size, which clears a canvas, and then filled it white, so any resize (a window resize, a
  phone or tablet turned on its side) erased the drawing. The picture is now copied before the
  canvas is resized and put back afterwards; a smaller window crops it.
- A window resized to nothing no longer costs the ePaint picture. The copy was held in a local
  variable, so a resize to a zero-sized canvas (a hidden tab, a collapsed layout) dropped it and
  the next resize back to a visible size had nothing to put back: measured in Chrome, 1116 inked
  pixels before and 0 after. The copy is now kept until there is somewhere to put it.
- A stroke drawn while the ePaint window is resized no longer breaks in two, and a shape being
  dragged is no longer stamped into the picture. Sizing a canvas also resets the drawing path and
  the page kept the pre-resize snapshot, so a pen stroke lost the segment across the resize (a
  247 px gap, measured) and an abandoned rectangle preview was left behind (4000 inked pixels
  where the finished drawing has 1440). The stroke now restarts from the last point and the
  preview is taken off before the canvas is resized, and redrawn on the refreshed snapshot so a
  drag released without a further pointer move still keeps its shape.
- Clear sticks in the ePaint web app when the window is collapsed to nothing. The handler fills
  the canvas, which is zero-sized at that point, while the picture kept for the next resize was
  left alone, so widening the window brought the cleared drawing back. Clear now drops that copy
  too.
- The Tetris web app starts when the page loads. `start()` called an `update()` function that
  did not exist, so it stopped with `ReferenceError: update is not defined` before it started the
  drop timer: pieces never fell, and the same happened when the game restarted after game over.
  `update()` now writes the score, lines and level to the header.
- A placement in the eBlocks web app that fills a row and a column at once clears both.
  `checkLines()` cleared the full rows before it looked at the columns, which emptied the cell
  the column shared with the row, so the column stayed on the board and was not scored. Full
  rows and columns are now found first and then cleared together.
- The eTimer web app works in browsers without the Notification API (iOS Safari before 16.4, some
  embedded web views). It read `Notification.permission` unguarded, so the script stopped with a
  `ReferenceError` on load, and at the end of every timer the display stayed at `00:00` instead of
  resetting to the full length.
- The eConverter web app shows whole results for miles and acres. It used rounded rates for the
  mile (1609.34 m), the square foot (0.092903 m²) and the acre (4046.86 m²), so 1 mi showed as
  5279.99 ft, 1 acre as 43560.1 ft² and 1 km as 0.621373 mi. The rates are now the exact
  definitions (1609.344 m, 0.09290304 m², 4046.8564224 m²): 5280 ft, 43560 ft², 0.621371 mi.
- The eVirus Tower Defense web app pays 10 points and 5 gold once for each virus destroyed. A
  bullet that landed on a virus another bullet had already destroyed paid again, as did one that
  landed on a virus that had already got through, so towers firing together at the same virus
  inflated the score and gold; a virus destroyed by splash damage next to the target paid nothing.
- The Minesweeper web app ends the game when it is won. `checkWin()` showed the "You Win" alert
  without setting `gameOver`, and the flood fill that opens empty cells calls it once per cell it
  opens, so a game won by opening an empty area showed the alert again for each of those cells.
  The board also stayed live after a win: clicking a mine that was still closed showed
  "Game Over", and mines could still be flagged.
- Two turns pressed within one move no longer reverse the Snake web app into itself. `setDir()`
  checked each turn against the current direction and replaced it at once, so moving right and
  pressing Up then Left before the next move set the direction to left, and the next move ran the
  head into the body. Turns now wait for the next move, each checked against the one before it
  (at most two are kept).
- `generate_apps_json.py` sets `meta.total_apps`. It built `meta` with `version`,
  `lastUpdated`, `org` and `hubUrl` but never `total_apps`, so a freshly generated
  `data/apps.json` failed the project's own validator.
- `validate_apps.py` rejects an app `version` with trailing text. `VERSION_RE` had no
  end anchor, so `"1.2.3beta"`, `"1.0.0-rc1"` and `"1.0.0; DROP TABLE"` all validated.
  The check also uses `fullmatch` rather than `match`: Python's `$` matches just before
  a final newline, so `"1.2.3\n"` passed even with the anchor added.
- `schemas/app-metadata.schema.json` anchors the per-app `version` pattern. The schema is
  a second, consumer-facing gate and its pattern was unanchored while the sibling
  `meta.version` pattern was already anchored, so a consumer validating with the schema
  alone still accepted `"1.2.3beta"` -- which `js/marketplace.js` interpolates into
  `innerHTML`.
- `release-app.yml` fails the release when a `*-v*` tag does not yield a bare `x.y.z`
  version. It copies everything after `-v` straight into the app record, so a tag such as
  `eoffice-desktop-v1.2.3-beta` would have published a catalogue the validator rejects.
- `test_app_lifecycle` now checks the apps. It guarded every check with `#ifdef EAPPS_BUILD_<CATEGORY>`,
  but `tests/CMakeLists.txt` never passed those defines, so it ran 0 assertions and always passed.
  The enabled categories are now compiled in and `esettings` and `ebot` are linked. The test fails
  when no check runs, and when the number of categories it checked differs from the number of
  `EAPPS_BUILD_<CATEGORY>` options that are ON.
- A `-DBUILD_TESTING=ON` build with `EAPPS_BUILD_CONNECTIVITY=OFF` failed to link (`library 'eremote' not found`,
  `library 'ewifi' not found`): `tests/CMakeLists.txt` built `test_eremote`, `test_ewifi` and `test_ewifi_shellsafe`
  unconditionally. Those three tests are now only built when the connectivity apps are.
- `eapps_base64_decode()` returns -1 for input that is not Base64. It checked only the first two characters
  of each 4-character group, so a character outside the alphabet in the 3rd or 4th place (`"SGVsbG8!"`)
  was decoded as all one bits and the call returned bytes that were never encoded. It also accepted `=`
  followed by data (`"SG=k"`) and padding before the last group (`"SGk=SGk="`).
- `eapps_format_file_size()` shows a size that rounds up to 1024.0 of a unit as 1.0 of the next unit:
  1048575 bytes is `"1.0 MB"`, not `"1024.0 KB"`, and 1 GiB - 1 byte is `"1.0 GB"`, not `"1024.0 MB"`.
- `eapps_hexdump()` writes every byte into a buffer of exactly `3 * len` bytes. It stopped while fewer than
  4 bytes were left, so the last byte was dropped: `{0xDE, 0xAD, 0xBE}` into 9 bytes gave `"DE AD"`, not
  `"DE AD BE"`, and one byte into 3 bytes gave `""`.
- `scripts/validate_apps.py` checks the types that `schemas/app-metadata.schema.json` gives the catalogue's
  fields. A non-string app `id`, app `category` or category `id`, or a `meta` that is not an object, made it
  stop with a `TypeError`/`AttributeError` traceback instead of listing the violation, and a non-string `name`,
  empty or non-string `platform` and `tags` entries, and an `id` ending in a newline passed.
- eBot's `models` and `tools` lists show each entry once. `ebot_fetch_models()` and `ebot_fetch_tools()` began
  the search for the next `"name"` one character into the reply, which found the first entry again, so a
  reply with two models listed three (`eai-tiny`, `eai-tiny`, `eai-base`).
- `ewifi_vault_add()` updates a saved network when the vault is full. It checked for a free slot before
  looking up the SSID, so once all 32 slots were in use a new password, note or auto-connect setting for a
  network already in the vault was rejected and the old one kept. Only a new SSID now needs a free slot.
- The eConverter web app shows results with six integer digits correctly. It stripped trailing zeros even
  when the number had no decimal point, so `1 km` to `cm` showed `1` instead of `100000` and `500 kg` to `g`
  showed `5`. Only zeros after the decimal point are dropped now (`1.00000e+6` is shown as `1e+6`).

## [3.0.1] - 2026-05-16

### Production Release — Unified EmbeddedOS-org v3.0.1

This is the synchronized production release across all 18 EmbeddedOS-org repos.

### Fixed
- Improved string safety across multiple apps (`eWiFi`, `eBot`, `eRemote`) by ensuring explicit null-termination for all `strncpy` calls.
- Updated `eWiFi` simulation data labels to clearly distinguish mock credentials from production environment configurations.
- Refactored `SCPY` macro in `eRemote` to handle bounds checking and null-termination automatically.

## [2.1.0] - 2026-04-04
- Refreshed governance: LICENSE, NOTICE, CITATION.cff, SECURITY.md
- CI/CD pipelines hardened: release.yml, book-build.yml, video-build.yml, deploy-pages.yml
- Release artifacts produced for: Linux x64/arm64, macOS x64/arm64, Windows x64, Docker, plus per-repo embedded/mobile/extension targets
- mdBook documentation built and deployed to GitHub Pages
- Promo video rendered and attached as a release asset
- 
## [3.0.0] - 2026-05-13

### Production Release — Unified EmbeddedOS-org v3.0.0

This is the synchronized production release across all 18 EmbeddedOS-org repos.

- Refreshed governance: LICENSE, NOTICE, CITATION.cff, SECURITY.md
- CI/CD pipelines hardened: release.yml, book-build.yml, video-build.yml, deploy-pages.yml
- Release artifacts produced for: Linux x64/arm64, macOS x64/arm64, Windows x64, Docker, plus per-repo embedded/mobile/extension targets
- mdBook documentation built and deployed to GitHub Pages
- Promo video rendered and attached as a release asset

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- AI capability registry (`schemas/ai-capabilities.registry.json`): curated
  vocabulary of 8 capabilities (`camera_frames`, `mic_frames`, `speaker_frames`,
  `inference.local`, `inference.cloud`, `npu`, `location`, `contacts`) with
  fail-closed default access levels. `scripts/validate_apps.py` now rejects any
  `ai_capabilities` key not present in the registry.
- Install-time permission model (`docs/ai-capability-permissions.md`):
  declared access level -> allow/ask/deny UX, bound to the #162 envelope claims
  and the eIPC `Message.Capability` field.

## [2.1.0] - 2026-04-04

### Added
- SECURITY.md with vulnerability disclosure policy and severity classification
- CONTRIBUTING.md with development guidelines and PR process
- CODE_OF_CONDUCT.md (Contributor Covenant v2.1)
- GitHub issue templates (bug report, feature request) and PR template
- Logging framework (`core/common/include/eapps/log.h`, `core/common/src/log.c`)
- Unit tests: test_http, test_platform, test_canvas, test_theme, test_widgets, test_log
- Integration tests: registry lifecycle, app category isolation
- Fuzz harnesses: expression parser, HTTP response parser, base64
- SBOM generation (CycloneDX v1.5) via CMake module
- OSSF Scorecard workflow for supply-chain security scoring
- CodeQL SAST scanning on push/PR
- Dependabot for GitHub Actions and git submodules
- Security roadmap, threat model, and audit checklist documentation
- `.clang-format` and `.clang-tidy` for code quality enforcement
- `.editorconfig` for consistent formatting across editors
- `CODEOWNERS` for automated review assignment
- Production-grade CI/CD with full release pipeline for all platform categories
- eMaps — privacy-first maps & navigation app (OpenStreetMap)
- Multi-platform restructure: web-apps, mobile-apps, desktop-apps, browser-extensions, CLI tools, enterprise
- eServiceApps Flutter project extraction
- eDB embedded database integration
- Platform-specific release infrastructure (Windows .exe, macOS .dmg, Linux .AppImage)
- Stable release workflow with 3-gate validation (CI → build → integrity)
- Release-all orchestrator for coordinated multi-platform releases
- Desktop app builds: eOffice (Electron), EoStudio (PyInstaller), EoSim (PyInstaller+Docker), eBrowser (C/CMake)
- Mobile app builds: eRide, eSocial, eTrack, eTravel, eWallet, eMaps (Flutter)
- Browser extension builds: Chrome, Firefox, Edge, Safari
- VS Code extension build pipeline
- CLI tools build pipeline (Node.js, Python, PowerShell)
- Enterprise Docker/Helm build pipeline
- Web apps deployment (GitHub Pages)

### Changed
- CI workflow: added clang-tidy step, coverage reporting, pinned actions to SHA
- Nightly workflow: added ASan/UBSan and Valgrind steps
- Weekly workflow: added full static analysis and dependency audit
- Release workflow: added SBOM generation step
- `cmake/eos.cmake`: added `-frandom-seed` for reproducible builds
- `cmake/linux.cmake`: added `SOURCE_DATE_EPOCH` support
- Version bumped from 0.1.0 to 2.1.0

### Fixed
- Version badge in README now shows 2.1.0
- Replaced all .zip download URLs with platform-specific formats

## [2.0.0] - 2026-04-01

### Added
- 38 applications across productivity, media, games, connectivity, and security categories
- Cross-platform support: Linux, Windows, macOS, EoS (embedded), Web (WASM)
- Core libraries: common, ui, storage, network, platform
- LVGL v9.1 UI framework integration
- CI/CD pipeline with nightly, weekly, and release workflows
- EoSim platform simulation testing
- 7 unit tests covering core modules
- cppcheck static analysis integration

### Changed
- Project version bumped from 0.1.0 to 2.0.0

## [0.1.0] - 2026-03-31

### Added
- Initial release of eApps
- Complete CI/CD pipeline with nightly, weekly, and QEMU sanity runs
- Full cross-platform support (Linux, Windows, macOS)
- ISO/IEC standards compliance documentation
- MIT license

[Unreleased]: https://github.com/embeddedos-org/eApps/compare/v2.1.0...HEAD
[2.1.0]: https://github.com/embeddedos-org/eApps/compare/v2.0.0...v2.1.0
[2.0.0]: https://github.com/embeddedos-org/eApps/compare/v0.1.0...v2.0.0
[0.1.0]: https://github.com/embeddedos-org/eApps/releases/tag/v0.1.0
