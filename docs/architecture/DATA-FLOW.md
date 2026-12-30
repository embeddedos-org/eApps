# eApps: Data flow

- Status: Proposed
- Last verified against: master at 0cb927e
- Organisation design: EoS v10.2.1 (`.github/docs/ecosystem/`)

## Data objects and formats

| Object | Format | Defined in | Cross-repository contract |
| --- | --- | --- | --- |
| Catalog | JSON object with `meta`, `categories`, `apps` | [`data/apps.json`](../../data/apps.json), [`schemas/app-metadata.schema.json`](../../schemas/app-metadata.schema.json) | None. No contract index row covers an application catalog entry (EI29) |
| Catalog entry | Required `id` (`^[a-z0-9][a-z0-9-]*$`), `name`, `category`; optional `description`, `platform` (non-empty list), `icon`, `repo`, `source`, `version` (`x.y.z`), `releaseUrl`, `downloadUrl`, `tags`, `test_status`, `test_label`, `ai_capabilities`. App entries allow additional properties; the catalog also uses `downloads` (82 entries), `type`, `platforms`, `tests_passed`, `test_count`, `release` (6 each) | [`schemas/app-metadata.schema.json`](../../schemas/app-metadata.schema.json); field census of the 124 entries at 0cb927e | None. No digest, signature, compatibility or licence field exists |
| Platform values | 54 distinct `platform` strings, from `android` (54 entries), `ios` (53), `eos` (49) and `freebsd` (49) to image formats such as `qcow2` and `vmdk` | [`data/apps.json`](../../data/apps.json); labels in [`js/marketplace.js`](../../js/marketplace.js) `PLATFORM_LABELS` | None; no compatibility record (EC08) backs them |
| AI capability vocabulary | JSON object `capabilities` mapping eight dotted names to entries with `default_access` | [`schemas/ai-capabilities.registry.json`](../../schemas/ai-capabilities.registry.json) | None. [`docs/ai-capability-permissions.md`](../ai-capability-permissions.md) describes a binding to eIPC `Message.Capability`; not implemented in this repository |
| App preferences | INI-style text file `<app_id>.ini` (`key=value`) in the working directory | [`core/storage/src/prefs.c`](../../core/storage/src/prefs.c) | None |
| eBot request and response | HTTP/1.1 over TCP with `Content-Type: application/json`; request bodies such as `{"message": ...}` to `POST /v1/chat`; reply read from field `response` or `text`, tool calls from `tool_call` | [`apps/ebot/ebot.c`](../../apps/ebot/ebot.c) | None (EC11 covers model bundles, not this API; EI29) |
| eWiFi scan results and saved networks | In-memory structs such as `ewifi_network_t` | [`apps/ewifi/ewifi.h`](../../apps/ewifi/ewifi.h) | None |
| eRemote codes, scenes and schedules | In-memory structs `eremote_ir_code_t`, `eremote_scene_t`, `eremote_schedule_t` | [`apps/eremote/eremote.h`](../../apps/eremote/eremote.h) | None |
| Web-app local data | Browser `localStorage` keys such as `eos_notes` and `eos_tasks` | [`web-apps/enote/index.html`](../../web-apps/enote/index.html), [`web-apps/etrack/index.html`](../../web-apps/etrack/index.html) | None |
| Flutter service-app data | Cloud Firestore documents in collections named by `AppConstants` (for example `AppConstants.groupsCollection`); Firebase Authentication users | [`mobile-apps/eserviceapps/lib/features/esocial/services/group_service.dart`](../../mobile-apps/eserviceapps/lib/features/esocial/services/group_service.dart); `AppConstants` lives in an tracked in [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) `lib/core/constants/app_constants.dart` | None. Identity and durable data sit with a third-party service rather than eSec and eDB |
| Firebase project configuration | `firebase.json` and companion Firestore configuration files | [`service-apps/`](../../service-apps) and seven `mobile-apps/` projects | None |
| Extension update manifests | Chrome `gupdate` XML, Firefox update JSON | [`updates/chrome-updates.xml`](../../updates/chrome-updates.xml), [`updates/firefox-updates.json`](../../updates/firefox-updates.json) | None |
| Release assets | GitHub Release attachments; [`release.yml`](../../.github/workflows/release.yml) also writes `SHA256SUMS.txt`, `sbom.cdx.json`, `sbom.spdx.json` and cosign bundles | [`.github/workflows/release.yml`](../../.github/workflows/release.yml) | EC07 applies in the target state; no release at 0cb927e carries these files (`gh release view v1.9.0` lists one promo video) |
| Prebuilt packages | `.xpi` and `.vsix` files, image README placeholders | [`dist/`](../../dist) | None |

## Flow diagram

Current state.

```mermaid
flowchart LR
  dev["Maintainer edits data/apps.json"] --> pr["Pull request"]
  pr --> ci["ci.yml validate-apps: validate_apps.py + unit tests"]
  tag["Push tag APPID-vX.Y.Z"] --> rel["release-app.yml"]
  rel --> ghrel["GitHub Release (no files attached)"]
  rel -->|"update-catalog: sets apps[id].version, meta.lastUpdated, commits to default branch"| json["data/apps.json on master"]
  pr -->|"merge"| json
  json --> deploy["deploy-marketplace.yml"]
  deploy --> pages["GitHub Pages: index.html fetches data/apps.json"]
  pages --> user["Visitor browser"]
  user -->|"downloadUrl / releaseUrl links"| ghrel
  bext["build-browser-extensions.yml"] -.-> upd["updates/*.xml, *.json"]
  upd -->|"releases/latest/download"| browser["Installed eOffice extension"]
```

Runtime data inside the applications, current state:

```mermaid
flowchart LR
  subgraph NATIVE["Native app process (Z3 when on a device)"]
    app["LVGL app"] --> prefs["eapps_prefs: APPID.ini"]
    ebot["eBot"] -->|"JSON over HTTP"| eai["eAI eBot server, default 127.0.0.1:8080"]
    wifi["eWiFi engine: fixed scan table"]
  end
  subgraph WEB["Web app in a browser"]
    page["index.html script"] --> ls["localStorage eos_*"]
  end
  subgraph FLUTTER["Flutter service app"]
    svc["features/*/services"] --> fs["Cloud Firestore"]
    auth["auth provider (untracked lib/core)"] --> fa["Firebase Authentication"]
  end
```

## Flow-matrix rows

The [flow matrix](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/baseline/flow-matrix.csv) defines flows F01 to F34 between zones Z0 to Z6. eApps applications are Z3 workloads (glossary; ADR-207); its workflows run in Z5. The rows below are those eApps takes part in or must deny. Rows not listed (F01 to F05, F07, F09 to F12, F14 to F18, F22, F23, F27) involve no eApps component.

| Flow | Source to destination | Required authority or constraint (flow matrix) | Negative acceptance (flow matrix) | eApps status |
| --- | --- | --- | --- | --- |
| flow F06 | Z2 operator API to Z1 trustd | Verified user, operation and target scope | Wrong role, expired approval | Not applicable today. If eApps carries the Operator UX cluster, its UI feeds the operator API, and the matrix has no row for that hop (tracked in [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) gap, see [README](README.md#design-flow-traceability)) |
| flow F08 | Z2 operator API or workflowd to Z2 deviced | Current decision and allowed operation | Reject unauthorized or expired request | Same as flow F06 |
| flow F13 | Z3 agent or MCP adapter to Z2 workflowd | Task, tool schema, budgets, caller identity | Injection, undeclared tool, cancel or restart | Not applicable: eBot lists server tools (`GET /v1/tools`) but proposes nothing to a workflow service |
| flow F19, flow F20, flow F21 | Z6 artifact service to Z4 updated to Z0 boot or update path | Verified metadata and digest, compatible safe maintenance state, slot and health result | Wrong signer, corrupt or expired package; interruption; restart or failure | Not applicable as written (firmware). No row covers an application package; EI32 |
| flow F24 | Z5 CI to Z5 independent signer | Source digest, tests, role separation | Unapproved candidate rejected; no key export | Not implemented: eApps release workflows publish without a separate reviewed release intake. EI27, OD-11 |
| flow F25 | Z5 independent signer to Z6 artifact service | Signed manifest and actual artifact digest | Consumer verification failure | Not implemented: no signed manifest on any release; catalog entries carry no digest. EI21, EI27 |
| flow F26 | Z3 enterprise connector to Z2 workflowd | Specific user rights and connector consent, no device commands | Unapproved recipient, channel or data scope | Not implemented: [`extensions/`](../../extensions) folders are eOffice integration scaffolds; owner and zone tracked in [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| flow F28 | Z3 any to Z0 output or driver | DENY | Direct access negative test | Must deny (required control); no negative-test job. See [SECURITY-ARCHITECTURE.md](SECURITY-ARCHITECTURE.md) |
| flow F29 | Z3 any to Z1 key export or audit delete | DENY | No raw keys or audit deletion | Must deny (required control); no negative-test job |
| flow F30 | Z2 ordinary or Z3 any to Z4 activation or slot write | DENY | No maintenance access without separate role | Must deny (required control). [`docs/wasm-runtime-integration.md`](../wasm-runtime-integration.md) proposes an app update path that the design does not place (tracked in [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) gap) |
| flow F31 | Z5 coding agent or CI identity to Z5 production signing key | DENY | Self-sign or self-approve rejected | Must deny; enforcement is the organisation release policy (OD-11, EI27) |
| flow F32, flow F33, flow F34 | Z6 to Z0; Z3 model worker to arbitrary node; MQTT to Z0 | DENY | Remote bypass fails; sandbox negative test; broker ACK is not permission | Not applicable: no fleet path, model worker or MQTT client in eApps |

## Persistence

| Data | Where it persists | Notes |
| --- | --- | --- |
| Catalog | Git history of [`data/apps.json`](../../data/apps.json); GitHub Pages copy | `meta.lastUpdated` 2025-05-28 at 0cb927e |
| Preferences | `<app_id>.ini` relative to the process working directory | [`core/storage/src/prefs.c`](../../core/storage/src/prefs.c); no app calls the API |
| eWiFi and eRemote state | Process memory | Fixed tables filled at init ([`apps/ewifi/ewifi_engine.c`](../../apps/ewifi/ewifi_engine.c), [`apps/eremote/eremote_engine.c`](../../apps/eremote/eremote_engine.c)) |
| Web-app data | Browser `localStorage` | Per origin of the Pages site |
| Flutter service-app data | Cloud Firestore and Firebase Authentication of the project in each `firebase.json` | Deployment not verified |
| Release assets | GitHub Releases (162 releases listed by `gh release list`) | No retention policy recorded in this repository |
| CI logs | GitHub Actions run logs | No evidence store (EC06) is used |

## Provenance and evidence records produced

- **ADR-205 (provenance, signing separation)**: [`.github/workflows/release.yml`](../../.github/workflows/release.yml) contains steps that generate checksums, two SBOM files and cosign signature bundles for `vX.Y.Z` tags. The SBOM content is fixed text in the workflow (it names LVGL 9.1.0 and SDL2 2.x), not generated from the resolved build. The last three `release.yml` runs (tags v1.7.0, v1.8.0, v1.9.0) concluded `failure` (`gh run list --workflow release.yml`), and no release carries these files, so no provenance record exists yet.
- **ADR-208 (typed evidence)**: the only test evidence is CI run logs, for example run 49475229319 at 0cb927e. Catalog fields `test_status` (114 entries say `passing`), `test_label` and `meta.total_tests` (2883) are written by hand; the README says some `meta` fields are hand-set and not current ([`README.md`](../../README.md), "Status"). No test receipt (EC06) is produced.
- **Licence data (register K05, V1033)**: no catalog field records an artifact licence; licence statements in the repository differ ([`LICENSE`](../../LICENSE) MIT; [`cli-tools/essh/pyproject.toml`](../../cli-tools/essh/pyproject.toml) Apache-2.0).

## Current state

- The catalog is the single data source for the storefront ([`js/marketplace.js`](../../js/marketplace.js) `DATA_URL = 'data/apps.json'`).
- Catalog versions are written by tag pushes through `release-app.yml` without a build artifact attached (`files:` is commented out in the `create-release` job).
- Catalog consistency at 0cb927e, measured with a Python script over [`data/apps.json`](../../data/apps.json): 26 of 124 entries name a `source` path that does not exist in the repository (for example `desktop-apps/eostudio/`), and 114 entries have a `version` that differs from the version in their `releaseUrl` (for example `eoffice-chrome`: `version` 1.7.0, release `eoffice-chrome-v1.0.0`).
- Six `health` entries name repositories outside the organisation; none has a `releaseUrl` or `downloadUrl`.
- [`data/platform-matrix.json`](../../data/platform-matrix.json) is an empty file (0 bytes).
- Of the flow-matrix rows, eApps produces none of the authorized flows today; it is a candidate producer for flow F24 and flow F25 and must deny flow F28 to flow F31.

## Target state (v10.2.1)

- Each catalog entry names an artifact that passed release: digest, signature and compatibility fields (EI21; ADR-203 decision 7), with the signature produced on the release path through an independent signer (flow F24, flow F25; ADR-205).
- The catalog is fed by selected, released artifacts (node DEP "Selected stack artifact" to node PORTAL "verified catalog" in `diagrams/02-ownership-and-dependencies.mmd`), and compatibility comes from embeddedos-stack records (EC07, EC08) rather than hand edits (ADR-203, EI32).
- Test status shown in the catalog is derived from typed evidence for the exact artifact (ADR-208; EC06), or shown as "not run".
- Releases carry an EC07 component manifest and an SBOM generated from the actual build (EI27).
- Applications that store identity or durable data use eSec and eDB in EoS profiles (ADR-207 decision 8; EI21 for eOffice).

## Gaps

| Gap | Evidence | Tracked by |
| --- | --- | --- |
| No digest, signature or compatibility fields in schema or catalog | [`schemas/app-metadata.schema.json`](../../schemas/app-metadata.schema.json) properties; field census of [`data/apps.json`](../../data/apps.json) | EI21 |
| No licence field for register K05 | [`schemas/app-metadata.schema.json`](../../schemas/app-metadata.schema.json) | tracked in [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| Catalog test status and counts are hand-set, not derived from evidence | 114 `test_status: passing` entries and `meta.total_tests` in [`data/apps.json`](../../data/apps.json) | [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| Catalog entries point at missing source paths and disagree with their release tags | 26 missing `source` paths; 114 `version`/`releaseUrl` mismatches | [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| Catalog lists products from repositories outside the organisation; no admission rule | Six `health` entries in [`data/apps.json`](../../data/apps.json) | tracked in [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| SBOM is fixed text, not generated from the build, and names a different LVGL version from the one the build fetches | [`.github/workflows/release.yml`](../../.github/workflows/release.yml) step "Generate SBOM (CycloneDX v1.5)"; [`CMakeLists.txt`](../../CMakeLists.txt) `GIT_TAG release/v9.2` | [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| No EC07 component release record or EC06 test receipt is produced | `release.yml` runs for v1.7.0 to v1.9.0 failed; release v1.9.0 assets | [eApps#106](https://github.com/embeddedos-org/eApps/issues/106), EI27, EI28 |
| Flutter service apps keep identity and data in Firebase; no design item places them | [`mobile-apps/eserviceapps/pubspec.yaml`](../../mobile-apps/eserviceapps/pubspec.yaml); ADR-207 decision 8 | tracked in [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| No flow-matrix row for an operator UI feeding the Z2 operator API, although the catalog places Operator UX in eApps | Flow matrix flow F06, flow F08; `component-catalog.md` | tracked in [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| `data/platform-matrix.json` is empty while the README lists it | [`data/platform-matrix.json`](../../data/platform-matrix.json) (0 bytes) | [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
