# eApps: Architecture document set

- Status: Proposed
- Last verified against: master at 0cb927e
- Organisation design: EoS v10.2.1 (`.github/docs/ecosystem/`)

This directory is the architecture document set for eApps, written to the organisation [architecture template](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/architecture-template.md). The [adoption map](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/adoption-map.md) assigns eApps the **standard set**: all eight files, each with every required heading. Depth follows the repository (template rule 9): every one of the 36 subsystems found at 0cb927e has a subsection in [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md), and the [design-flow traceability](#design-flow-traceability) section traces the repository to the v10.2.1 catalog, register, flow matrix, diagrams, stages and contracts (rule 8).

## Role in the ecosystem

eApps is a **domain application** repository on runtime layer **L10** (adoption map row "Domain applications (L10)"; `architecture.md` layer table: "L10 Domain applications: eApps, eos-health, eos-aero, customer domain packages"). The organisation architecture (`architecture.md`, repository ownership table) gives it this responsibility:

| Field | Value (from `architecture.md`) |
| --- | --- |
| Authoritative responsibility | Optional application catalog, compatible signed packages, distribution |
| Explicitly not owned | Boot or init, unrestricted installation |
| Current state recorded by the design | Vendors plain copies of eDB, eBrowser and eOffice (182 files); catalog and schema have no digest, signature or compatibility fields; migration to pinned refs is EI21 |

The baseline annexes give eApps more than the ownership table does. The [component catalog](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/baseline/component-catalog.md) names "gateway UI/eApps" as the home of the **Operator UX** cluster, and the [capability register](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/baseline/capability-register.md) names eApps in F03, G01, K05, S2-26, S2-27, S2-41, S2-42, S2-45, S2-46, S2-48 and V1037. `architecture.md` layer L9 (Operator experience) records "No gateway operator UI owner". The traceability table below states what eApps implements of each.

In the [end-to-end flow](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/end-to-end-flow.md), eApps is named in stage 10 (Operate) as one of the optional applications, and in finding 19 ("application components duplicate core services"). In the glossary trust-zone model, applications run in zone Z3 (model workers, apps, agents and parsers).

What the repository holds today (details in [SYSTEM-OVERVIEW.md](SYSTEM-OVERVIEW.md) and [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md)):

- the application catalog [`data/apps.json`](../../data/apps.json), its schema [`schemas/app-metadata.schema.json`](../../schemas/app-metadata.schema.json), the AI capability vocabulary and the validator [`scripts/validate_apps.py`](../../scripts/validate_apps.py);
- a static storefront ([`index.html`](../../index.html), [`js/marketplace.js`](../../js/marketplace.js)) deployed to GitHub Pages;
- a C11/LVGL application suite ([`apps/`](../../apps), [`core/`](../../core), [`port/`](../../port)) built with [`CMakeLists.txt`](../../CMakeLists.txt);
- Flutter service apps backed by Firebase ([`mobile-apps/eserviceapps/`](../../mobile-apps/eserviceapps)), 33 web apps and scaffolds for browser extensions, IDE plugins, CLI tools and enterprise templates;
- copies of other organisation repositories under [`desktop-apps/`](../../desktop-apps) and eOffice integration copies under [`extensions/`](../../extensions).

```mermaid
flowchart LR
  stack["embeddedos-stack (composer)"] -. "target: selected, pinned artifacts" .-> eapps["eApps (L10, apps in Z3)"]
  eapps --> catalog["data/apps.json catalog"]
  catalog --> store["Storefront on GitHub Pages"]
  eapps --> suite["C/LVGL app suite"]
  suite --> eos["eos HAL headers (EoS port)"]
  eapps --> flutter["Flutter service apps"]
  flutter --> firebase["Firebase (outside the organisation)"]
  eapps -. "vendored copies today (EI21)" .-> copies["eDB, eBrowser, eOffice copies"]
  opux["Operator UX cluster, V1037 (design)"] -. "not implemented" .-> eapps
```

## Audited maturity

**Experimental** (Phase 1 audit, 2026-12-15, as printed in the adoption map). The adoption map prints no audit IDs for eApps. The repository README also labels itself "Experimental" ([`README.md`](../../README.md), section "Status").

## Document index

| File | Content |
| --- | --- |
| [SYSTEM-OVERVIEW.md](SYSTEM-OVERVIEW.md) | Purpose, scope, context, build and deployment targets |
| [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md) | Component table, public interfaces and one subsection per subsystem |
| [DATA-FLOW.md](DATA-FLOW.md) | Catalog, schemas, preferences, release data, flow-matrix rows, evidence |
| [DEPENDENCY-GRAPH.md](DEPENDENCY-GRAPH.md) | Pinned versions and where they are pinned, organisation repositories, vendored components, licences |
| [EXECUTION-FLOW.md](EXECUTION-FLOW.md) | Entry points, start-up and release sequences, workflow jobs, end-to-end stages, build DAG, update loop and qualification lanes |
| [ERROR-HANDLING.md](ERROR-HANDLING.md) | Error codes per component, timeouts, pass, fail and not-run semantics, recovery |
| [SECURITY-ARCHITECTURE.md](SECURITY-ARCHITECTURE.md) | Assets, zones, forbidden flows to deny, controls present and required |

### Subsystem coverage

Status: "described" means the subsystem has its own subsection in COMPONENT-DESIGN; the second part says whether the v10.2.1 design gives it a home.

| Subsystem | Path | Where described | Status |
| --- | --- | --- | --- |
| Catalog data | [`data/`](../../data) | COMPONENT-DESIGN "Catalog data"; [DATA-FLOW.md](DATA-FLOW.md) | Described; placed (eApps catalog) |
| Catalog schemas | [`schemas/`](../../schemas) | COMPONENT-DESIGN "Catalog schemas"; DATA-FLOW | Described; placed, no EC row (EI29) |
| Catalog and release scripts | [`scripts/`](../../scripts) | COMPONENT-DESIGN "Catalog and release scripts"; [ERROR-HANDLING.md](ERROR-HANDLING.md) | Described; placed |
| Storefront | [`index.html`](../../index.html), [`css/`](../../css), [`js/`](../../js), [`assets/`](../../assets), [`icons/`](../../icons) | COMPONENT-DESIGN "Storefront"; [EXECUTION-FLOW.md](EXECUTION-FLOW.md) | Described; placed as catalog, no zone |
| Core common | [`core/common/`](../../core/common) | COMPONENT-DESIGN "Core common"; ERROR-HANDLING | Described; placed (L10 app code) |
| Core UI | [`core/ui/`](../../core/ui) | COMPONENT-DESIGN "Core UI" | Described; placed (L10 app code) |
| Core storage | [`core/storage/`](../../core/storage) | COMPONENT-DESIGN "Core storage"; DATA-FLOW | Described; placed (local app state) |
| Core network | [`core/network/`](../../core/network) | COMPONENT-DESIGN "Core network"; ERROR-HANDLING | Described; not placed (networking is eNet and `eos/net`) |
| Core platform | [`core/platform/`](../../core/platform) | COMPONENT-DESIGN "Core platform" | Described; placed (app-side adapter) |
| Ports | [`port/`](../../port) | COMPONENT-DESIGN "Ports"; EXECUTION-FLOW | Described; eos HAL consumer not recorded (gap) |
| Toolchains | [`cmake/`](../../cmake) | COMPONENT-DESIGN "Toolchains"; [DEPENDENCY-GRAPH.md](DEPENDENCY-GRAPH.md) | Described; outside ebuild |
| LVGL configuration | [`extern/`](../../extern) | COMPONENT-DESIGN "LVGL configuration"; DEPENDENCY-GRAPH | Described; upstream UI |
| eWiFi | [`apps/ewifi/`](../../apps/ewifi) | COMPONENT-DESIGN "eWiFi"; [SECURITY-ARCHITECTURE.md](SECURITY-ARCHITECTURE.md) | Described; placed (optional app, Z3) |
| eRemote | [`apps/eremote/`](../../apps/eremote) | COMPONENT-DESIGN "eRemote" | Described; placed (optional app, Z3) |
| eBot | [`apps/ebot/`](../../apps/ebot) | COMPONENT-DESIGN "eBot"; DATA-FLOW; ERROR-HANDLING | Described; placed, API without EC row (EI29) |
| Small app screens and suite | [`apps/`](../../apps) | COMPONENT-DESIGN "Small app screens and suite"; EXECUTION-FLOW | Described; placed (optional apps) |
| Kotlin Compose sources | `apps/{eguard,esession,etimer,eviewer}/` | COMPONENT-DESIGN "Kotlin Compose sources" | Described; not placed, no build root (gap) |
| Tests | [`tests/`](../../tests), [`run_all_tests.py`](../../run_all_tests.py) | COMPONENT-DESIGN "Tests"; ERROR-HANDLING; EXECUTION-FLOW | Described; stage 5 without EC06 |
| Mobile apps | [`mobile-apps/`](../../mobile-apps) | COMPONENT-DESIGN "Mobile apps"; DATA-FLOW | Described; not placed (gap) |
| Service backend | [`service-apps/`](../../service-apps) | COMPONENT-DESIGN "Service backend" | Described; not placed (gap) |
| Web apps | [`web-apps/`](../../web-apps) | COMPONENT-DESIGN "Web apps" | Described; placed (optional apps) |
| Browser extensions | [`browser-extensions/`](../../browser-extensions) | COMPONENT-DESIGN "Browser extensions" | Described; placed (optional apps) |
| eOffice integration extensions | [`extensions/`](../../extensions) | COMPONENT-DESIGN "eOffice integration extensions"; DEPENDENCY-GRAPH | Described; copies of eOffice (EI21; count gap) |
| IDE plugins | [`dev-tools/`](../../dev-tools) | COMPONENT-DESIGN "IDE plugins" | Described; not placed |
| CLI tools | [`cli-tools/`](../../cli-tools) | COMPONENT-DESIGN "CLI tools" | Described; not placed |
| Enterprise deployment templates | [`enterprise/`](../../enterprise) | COMPONENT-DESIGN "Enterprise deployment templates" | Described; not placed (gap) |
| Shared JavaScript | [`shared/`](../../shared) | COMPONENT-DESIGN "Shared JavaScript" | Described; owner question in EI33 |
| Desktop apps (copies) | [`desktop-apps/`](../../desktop-apps) | COMPONENT-DESIGN "Desktop apps"; DEPENDENCY-GRAPH | Described; to be removed (EI21) |
| Extension update manifests | [`updates/`](../../updates) | COMPONENT-DESIGN "Extension update manifests"; DATA-FLOW | Described; app update path not in design (EI32) |
| Prebuilt files | [`dist/`](../../dist) | COMPONENT-DESIGN "Prebuilt files"; DATA-FLOW | Described; images not owned (EI32) |
| Installer resources | [`installer/`](../../installer) | COMPONENT-DESIGN "Installer resources" | Described; installer owner open (EI32) |
| Workflows and templates | [`.github/`](../../.github) | COMPONENT-DESIGN "Workflows and templates"; EXECUTION-FLOW | Described; allowlist migration (EI18, #101) |
| Documentation collection | [`docs/`](../../docs) | COMPONENT-DESIGN "Documentation collection"; [design document reconciliation](#repository-local-adrs-and-design-documents) | Described; book not placed |
| Promo video | [`promo/`](../../promo) | COMPONENT-DESIGN "Promo video" | Described; outside every profile |
| Agent and contributor guidance | [`.ai/`](../../.ai) and root guides | COMPONENT-DESIGN "Agent and contributor guidance" | Described; no release authority (V1034 is elsewhere) |
| Repository governance files | [`README.md`](../../README.md), [`SECURITY.md`](../../SECURITY.md), [`LICENSE`](../../LICENSE) and others | COMPONENT-DESIGN "Repository governance files"; SECURITY-ARCHITECTURE | Described; EI16, EI35 |

## Design-flow traceability

One row per design item that names eApps, that eApps takes part in, or that the template asks to check. "Flow Fnn" is a [flow-matrix](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/baseline/flow-matrix.csv) row; "register Fnn" is a capability-register entry. The register entries were checked against `capability-register.md` and `capability-register.json` (292 entries); every seed entry from the keyword match was confirmed and G10, V1032 and V1033 were added. The G9 entries S2-41, S2-42, S2-45, S2-46 and S2-48 fall under crosswalk row T25 ("Enterprise connectors, media UX, apps, optional server and cloud"), which maps only the eOffice and eApps boundaries to EI21 and retains the rest "not re-planned"; they are recorded here without a new gap.

| Kind | Design item | eApps role in the design | Status | Evidence or reason |
| --- | --- | --- | --- | --- |
| Catalog cluster | Operator UX ("gateway UI/eApps": status, task and fault to authorized intent or approval) | Named home | not implemented | No component renders gateway readiness, faults or approvals; [`apps/ehmi/ehmi.c`](../../apps/ehmi/ehmi.c) is a 36-line screen; `architecture.md` L9 says no operator UI owner. Gap: tracked in [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| Catalog cluster | Specifications/composer (embeddedos-stack locks) | Consumer of selected artifacts | not implemented | Catalog versions come from tag pushes ([`release-app.yml`](../../.github/workflows/release-app.yml) job `update-catalog`), not stack locks. [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| Catalog cluster | Build/SDK/CI (ebuild, .github, EoStudio) | Consumer | partial | Own CMake and CPack build ([`CMakeLists.txt`](../../CMakeLists.txt)) and 31 workflows, outside ebuild adapters and the `.github` workflow guard. EI18, [eApps#101](https://github.com/embeddedos-org/eApps/issues/101) |
| Catalog cluster | Enterprise (eSyncBridge-Agents, eOffice) | Not the home | not applicable | eApps nevertheless holds [`enterprise/`](../../enterprise) templates and [`extensions/`](../../extensions) SaaS integrations that the design does not place. Gap: tracked in [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| Catalog cluster | Domain packages (eos-health, eos-aero) | Not the home | not applicable | The catalog lists six `health` products from repositories outside the organisation ([`data/apps.json`](../../data/apps.json)). Gap: tracked in [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| Catalog cluster | Media/graphics/audio; Model management; Agent/MCP | Consumer at most | not applicable | Media apps are 36-line screens; eBot is a client of an eAI server ([`apps/ebot/ebot.c`](../../apps/ebot/ebot.c)) |
| Register | register F03 eRegistry: package registry (owner "ebuild/eApps; artifact registry", gate G4) | Co-owner | partial | Catalog lists versions and download URLs; [`scripts/validate_apps.py`](../../scripts/validate_apps.py) checks format only; no pinned signed package resolution, dependency graph or rejection of untrusted or incompatible packages. Fields: EI21. Allocation and ebuild/eApps split: tracked in [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) gap |
| Register | register S2-26 ePackage: package manager and dependency resolver (refs F03, F09; gates G0, G4) | Co-owner | not implemented | No package manager or resolver in the repository. Same tracked in [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) gap as F03 |
| Register | register S2-27 eRegistry: binary, firmware and container artifact registry (refs F03, F04, B09; gate G4) | Co-owner | partial | GitHub Releases plus catalog; the 13 `os-images` entries point at placeholder releases ([`dist/eos-liveusb-README.txt`](../../dist/eos-liveusb-README.txt)). [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) and the F03 gap |
| Register | register G01 eAppManager: application lifecycle and supervision ("eos runtime; eApps distribution adapter", gate G9) | Distribution adapter | partial | Lifecycle struct and registry in [`core/common/`](../../core/common); no install, remove, permission or data-migration step; registry has no runtime caller. EI32, [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| Register | register G10 ePermissions (owner eSec) | Supplies declarations | not applicable | eSec owns enforcement; eApps supplies `ai_capabilities` declarations checked fail-closed by [`scripts/validate_apps.py`](../../scripts/validate_apps.py) |
| Register | register K05 eLicense: licence and entitlement tracking ("eApps + ebuild rights inventory", gate G9) | Co-owner | not implemented | [`schemas/app-metadata.schema.json`](../../schemas/app-metadata.schema.json) has no licence field; no backlog item allocates K05. Gap: tracked in [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| Register | register S2-41 eChat, S2-42 eMeet ("eOffice/eApps", gate G9) | Co-owner | not implemented | [`apps/echat/echat.c`](../../apps/echat/echat.c) is a 36-line screen; no conferencing component. Retained under crosswalk T25 |
| Register | register S2-45 eCRM, S2-46 eERP ("eApps enterprise integration", gate G9) | Owner | not implemented | No CRM or ERP set in [`enterprise/`](../../enterprise). Retained under crosswalk T25 |
| Register | register S2-48 eSearch ("eDB context fabric; eApps search UI", gate G9) | Search UI | not implemented | Storefront search covers only the catalog ([`js/marketplace.js`](../../js/marketplace.js)); no eDB-backed source. Retained under crosswalk T25 |
| Register | register V1037 Operator experience and accessibility ("gateway UI/eApps", gates G3, G6, G9) | Co-owner | not implemented | As for the Operator UX cluster; no backlog item allocates V1037. Gap: tracked in [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| Register | register V1032 Public claims and repository maturity truth (owner ".github/public portals") | Not named; eApps is a public claims surface | partial | The storefront shows hand-set `test_status` and `meta.total_tests`. [eApps#106](https://github.com/embeddedos-org/eApps/issues/106), EI16 |
| Register | register V1033 Standards applicability, licensing and data rights (owner "security/release/domain") | Not named; eApps holds licence statements | partial | [`LICENSE`](../../LICENSE) MIT; [`docs/book/book.md`](../book/book.md) and [`cli-tools/essh/pyproject.toml`](../../cli-tools/essh/pyproject.toml) state Apache 2.0. EI35 |
| Flow | flow F06, flow F08 (Z2 operator API to trustd and deviced) | Would feed the operator API if eApps carried Operator UX | not applicable | No eApps component calls an operator API; the flow matrix has no row from an operator UI into the Z2 operator API. Part of the Operator UX gap |
| Flow | flow F12, flow F13, flow F14, flow F15 | None | not applicable | eApps holds no agent, MCP adapter or model worker; eBot is a client of an eAI server |
| Flow | flow F19, flow F20, flow F21 (artifact to Z4 updater and boot path) | None as written | not applicable | These rows cover firmware; no row covers an application package. EI32 |
| Flow | flow F24, flow F25 (CI to independent signer to artifact service) | Producer of candidates | not implemented | Release workflows publish directly to GitHub Releases; the last three [`release.yml`](../../.github/workflows/release.yml) runs failed. EI27, OD-11 |
| Flow | flow F26 (Z3 enterprise connector to workflowd) | Holds connector scaffolds | not implemented | [`extensions/slack/config.json`](../../extensions/slack/config.json) is `{}`; see the unplaced-subsystem gap |
| Flow | flow F28, flow F29, flow F30 (forbidden from Z3) | Must deny | not implemented as evidence | Required controls in [SECURITY-ARCHITECTURE.md](SECURITY-ARCHITECTURE.md); stage 10 asks owners for negative tests with "jobs TBD". Gap: tracked in [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| Flow | flow F31 (forbidden: CI identity to production signing key) | Must deny | not implemented as evidence | Org release-signing policy owner is OD-11; EI27 |
| Flow | flow F32, flow F33, flow F34 | None | not applicable | No fleet path, no model worker and no MQTT client (`git grep -i mqtt` finds nothing) |
| Diagram | `diagrams/02-ownership-and-dependencies.mmd` node PORTAL "eApps, docs and portals: verified catalog" | Named | partial | Catalog exists but is not fed by node DEP "Selected stack artifact". [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| Diagram | `diagrams/00-end-to-end-flow.mmd` nodes S10 and S12 | Named in S10 | partial | Optional apps exist; issue templates in [`.github/ISSUE_TEMPLATE/`](../../.github/ISSUE_TEMPLATE) and [`linked-issue.yml`](../../.github/workflows/linked-issue.yml) feed S12 |
| Diagram | `diagrams/05-build-dag.mmd` | No node | not applicable | Application builds are not drawn in the DAG; see [EXECUTION-FLOW.md](EXECUTION-FLOW.md) |
| Diagram | `diagrams/06-runtime.mmd` node API "eos-apid: operator API Z2" | Not drawn | not applicable | Apps (Z3) are not drawn; Operator UX gap |
| Diagram | `diagrams/07-update-feedback.mmd` node STAGE "Authenticated distribution + local staging" | Target for app packages | not implemented | No staging or compatibility check for app packages. EI32 |
| Diagram | `diagrams/08-qualification-lanes.mmd` nodes E0 (claims EI16) and E5 (G9) | Claims cleanup; G9 expansion | partial | Claims in release titles and catalog fields are open (EI16, [eApps#106](https://github.com/embeddedos-org/eApps/issues/106)); EI32 is a G9 item |
| Diagram | `diagrams/01-ecosystem.mmd` node CAT "Developer portals" | Not named | not applicable | The storefront is a public catalog the design does not list among portals (OD-12 covers only embeddedos-org.github.io and the website) |
| Diagram | `baseline/diagrams/01-system.mmd` node U "Operator API Z2"; `baseline/diagrams/05-update.mmd`; `baseline/diagrams/07-engineering.mmd` nodes V, L, K | Client; update states; review and signing | not applicable / not implemented / partial | Operator UX gap; app update states undefined (EI32); CI tests exist, signer separation does not (EI27) |
| Diagram | `diagrams/03`, `04`, `09`; `baseline/diagrams/02`, `03`, `04`, `06`, `08` | None | not applicable | Hardware, storage, control-authority and gate diagrams place no responsibility on eApps |
| Stage | 1 to 3 (intent, plan, hardware) and 8 (factory) | None | not applicable | No hardware or provisioning code |
| Stage | 4 Native build; 5 Verification | Own build and tests | partial | `ci.yml` jobs `build`, `build-categories`, `sanitize`, `validate-apps`; no EC06 receipt. EI28 |
| Stage | 6 Composition | Should consume selected artifacts | not implemented | No embeddedos-stack manifest pins eApps. [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| Stage | 7 Release | Producer | partial | [`release.yml`](../../.github/workflows/release.yml) failing; [`release-app.yml`](../../.github/workflows/release-app.yml) attaches no files. EI27, [eApps#105](https://github.com/embeddedos-org/eApps/issues/105) |
| Stage | 9 Deploy; 11 Update | Not specified for apps | not implemented | The design does not describe app installation or update. EI32 |
| Stage | 10 Operate | Named owning repository | partial | Optional apps exist; forbidden-flow evidence lane open (gap above) |
| Stage | 12 Feedback and change | Participant | implemented | Issue templates and the linked-issue workflow in [`.github/`](../../.github) |
| Contract | EC07 Component release | Producer (target) | not implemented | No component manifest on any release. EI27 |
| Contract | EC06 Test receipt | Producer of evidence (target) | not implemented | CI logs only. EI28 |
| Contract | EC08 Stack lock | Consumer (target) | not implemented | Catalog not derived from a lock. EI32 |
| Contract | EC09 Programming and installation | Referenced by EI21 and EI32 | not applicable | EC09 covers firmware by eFirmware and eBoot. EI32 |
| Contract | EC11 Model bundle and task | eBot talks to eAI | not applicable | eBot's HTTP API is outside EC11. EI29 |
| Contract | EC04 Hardware/software interface (eos HAL headers) | Unlisted consumer | partial | [`port/sdl2/lv_port_disp_sdl2.c`](../../port/sdl2/lv_port_disp_sdl2.c), [`port/eos/lv_port_indev_eos.c`](../../port/eos/lv_port_indev_eos.c) call the eos HAL. Gap: tracked in [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| Contract | EC17 Status/error ("all runtime components") | Producer | not implemented | Component-local error conventions (see [ERROR-HANDLING.md](ERROR-HANDLING.md)). Gap: tracked in [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| Contract | EC10, EC14, EC19 | None today | not applicable | No device event, agent or media path; EC19 names "operator UI" as a consumer, which depends on the Operator UX gap |

## Organisation ADRs

| ADR | Relation | Ratification status in this repository |
| --- | --- | --- |
| [ADR-203](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-203-one-composer-one-contract-index-domain-owned-schemas.md) One composer, one contract index, domain-owned schemas | Reference (ref), per the adoption map | Not started: there is no `decisions/` directory at 0cb927e, so `decisions/RATIFY-ADR-203.md` does not exist. Repository consequence in ADR-203: replace vendored copies with pinned references (EI21); verification row: "eApps contains no copied component trees; `apps.json` entries carry digest, signature and compatibility fields" in eApps `ci.yml` |

Other organisation ADRs place constraints on eApps that the target-state sections cite, without a ratification record here: [ADR-205](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-205-separate-draft-evidence-generation-signing-and-field-authority.md) (signing and evidence separation), [ADR-206](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-206-hardware-silicon-and-low-level-homes.md) (referenced by EI21), [ADR-207](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-207-runtime-domains-trust-zones-and-local-control-authority.md) (zones; its consequences list eApps among repositories that must move code) and [ADR-208](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-208-typed-evidence-per-target-operation-and-artifact.md) (typed evidence; a timeout or stub is never a pass).

## Contracts produced and consumed

The [contract index](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/contracts/contract-index.csv) (EC01 to EC19) names eApps as neither producer nor consumer in any row. The contract rows of the traceability table give the status of each contract that applies directly or through a backlog item. Interfaces the code produces or consumes without an index row: the catalog entry format ([`schemas/app-metadata.schema.json`](../../schemas/app-metadata.schema.json); EI29), the eBot HTTP API ([`apps/ebot/ebot.h`](../../apps/ebot/ebot.h); EI29) and the eos HAL calls in [`port/`](../../port) (untracked).

## Backlog items owned

| Item | Title | GitHub issue | eApps role |
| --- | --- | --- | --- |
| EI21 | Component boundary migrations | [eOffice#140](https://github.com/embeddedos-org/eOffice/issues/140) | Co-owner: "eApps vendored copies are replaced with pinned refs; the catalog schema and apps.json gain digest, signature and compatibility fields" |
| EI27 | Component release-lane conformance | [.github#60](https://github.com/embeddedos-org/.github/issues/60) | Co-owner: one tag-triggered release path in `release.yml` with checksums, SBOM, provenance and an EC07 manifest |
| EI28 | Typed results and not-run reporting in component repositories | [.github#61](https://github.com/embeddedos-org/.github/issues/61) | Co-owner: stubs and skips reported as not run |
| EI32 | Application package lifecycle | [eApps#104](https://github.com/embeddedos-org/eApps/issues/104) | Primary: release, install and update of app packages; installer and permission owner; catalog derived from stack artifacts |
| EI33 | Owners for unassigned components and tracks | [.github#63](https://github.com/embeddedos-org/.github/issues/63) | Co-owner: placement of "the eApps JavaScript authentication helper" |
| EI35 | Licence and version metadata consistency | [eOffice#142](https://github.com/embeddedos-org/eOffice/issues/142) | Co-owner: one licence statement and one version source |

Related items that name eApps without listing it as owner: EI29 ([embeddedos-stack#71](https://github.com/embeddedos-org/embeddedos-stack/issues/71), catalog entry and app-to-AI contract rows), EI18 (allowlisted workflows), EI16 (claims) and EI15 (private security track). Related open issues in this repository: [#101](https://github.com/embeddedos-org/eApps/issues/101) (consolidate CI workflows, approval-gated PR CI), [#83](https://github.com/embeddedos-org/eApps/issues/83) and [#72](https://github.com/embeddedos-org/eApps/issues/72) (generator), [#100](https://github.com/embeddedos-org/eApps/issues/100) (eVirusTower web tests not in CI), [#53](https://github.com/embeddedos-org/eApps/issues/53) (Android emulator test).

## Repository-local ADRs and design documents

There is no `docs/adr/` or `decisions/` directory at 0cb927e, so there are no repository-local ADRs. [`MEMORY.md`](../../MEMORY.md) has a decisions table whose only row is "None recorded yet". The design documents in the repository are reconciled below.

| Document | What it says | Relation to this set |
| --- | --- | --- |
| [`docs/architecture.md`](../architecture.md) | Layer diagram with a suite launcher, "38 Apps", startup `main -> lv_init -> eapps_theme_init -> eapps_registry_init -> suite_init`, memory budget, build targets | **Superseded** by [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md) and [EXECUTION-FLOW.md](EXECUTION-FLOW.md); its launcher flow and counts conflict with the code ([eApps#106](https://github.com/embeddedos-org/eApps/issues/106)) |
| [`docs/eapps-architecture.mmd`](../eapps-architecture.mmd) | Marketplace hub, source categories including EoStudio, `shared/` with flutter, libs and python | **Superseded**; conflicts with ADR-203 on copied components (EI21) and with the tree (`shared/` holds only `js/`; [eApps#106](https://github.com/embeddedos-org/eApps/issues/106)) |
| [`docs/marketplace-architecture.md`](../marketplace-architecture.md) | eApps as a "unified hub" that merges eOffice, EoStudio, EoSim, eServiceApps and eBrowser, with merge commands | **Conflict** with ADR-203 (one owner per component, no copied trees); tracked by EI21. Its hosting table (Docker Hub, VS Code Marketplace, TestFlight) is not verified |
| [`docs/ai-capability-permissions.md`](../ai-capability-permissions.md) | Capability declarations validated fail-closed, install-time prompts, grants minted into a signed envelope, eIPC `Message.Capability` checks | **Agrees** for the declaration part, which is implemented in [`scripts/validate_apps.py`](../../scripts/validate_apps.py); the runtime binding needs an installer owner the design does not name ([eApps#106](https://github.com/embeddedos-org/eApps/issues/106), EI32) |
| [`docs/wasm-app-model-study.md`](../wasm-app-model-study.md) | Study of a WASM (WAMR) app model with OTA app packages | **Agrees** as input; it records no decision |
| [`docs/wasm-runtime-integration.md`](../wasm-runtime-integration.md) | An "eApps runtime (EoS process)" with one WAMR instance per app, capability-gated host functions and app OTA with rollback | **Conflict**: it places an app runtime and an app update path inside eApps, while `architecture.md` lists "unrestricted installation" as not owned by eApps and ADR-207 routes updates through Z4 maintenance (flows F18 to F21; forbidden flow F30). Gap: tracked in [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| [`docs/adding-apps.md`](../adding-apps.md) | Steps to add a native app | **Agrees**, except step 5 ("`REG(<app_id>)` in `apps/suite/suite.c`"), which has no counterpart in the code ([eApps#106](https://github.com/embeddedos-org/eApps/issues/106)) |
| [`docs/porting-guide.md`](../porting-guide.md) | Steps to add a platform port | **Agrees** with [`port/CMakeLists.txt`](../../port/CMakeLists.txt) and [`cmake/`](../../cmake) |
| [`docs/platform-guide.md`](../platform-guide.md) | Build commands, including `./gradlew` targets | **Conflict** with the tree: no Gradle root is tracked. Gap: tracked in [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| [`docs/book/book.md`](../book/book.md) | Long-form reference, including signing and distribution paths, "Apache License 2.0" | **Superseded** for architecture; the signing paths it describes are not verified at 0cb927e; the licence line differs from [`LICENSE`](../../LICENSE) (EI35) |
| [`docs/wiki/`](../wiki) | Navigation pages generated from commit `3d51c47` that defer to the source tree | **Agrees** |
| [`docs/site/index.html`](../site/index.html) | Project landing page | **Agrees** in scope; deployed to the same Pages site as the storefront (see [EXECUTION-FLOW.md](EXECUTION-FLOW.md) gaps) |
| [`apps/eremote/README.md`](../../apps/eremote/README.md), [`desktop-apps/README.md`](../../desktop-apps/README.md), [`mobile-apps/README.md`](../../mobile-apps/README.md), [`shared/README.md`](../../shared/README.md) | Folder descriptions | eRemote and mobile READMEs **agree**; `desktop-apps/README.md` lists absent folders ([eApps#106](https://github.com/embeddedos-org/eApps/issues/106)) |

## Organisation design

- Package: <https://github.com/embeddedos-org/.github/tree/master/docs/ecosystem>
- End-to-end flow: <https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/end-to-end-flow.md>
- Adoption issue: <https://github.com/embeddedos-org/eApps/issues/103>
- Backlog issues: EI21 <https://github.com/embeddedos-org/eOffice/issues/140>, EI27 <https://github.com/embeddedos-org/.github/issues/60>, EI28 <https://github.com/embeddedos-org/.github/issues/61>, EI32 <https://github.com/embeddedos-org/eApps/issues/104>, EI33 <https://github.com/embeddedos-org/.github/issues/63>, EI35 <https://github.com/embeddedos-org/eOffice/issues/142>
- Architecture-gap checklist: <https://github.com/embeddedos-org/eApps/issues/106>

## How to keep the set current

1. Update the "Last verified against" line in every file when a statement is re-checked against a new commit.
2. Any change that adds, moves or removes a path cited here updates the citing file and the [subsystem coverage](#subsystem-coverage) table in the same pull request.
3. When EI21 lands (pinned references, new catalog fields), update [DEPENDENCY-GRAPH.md](DEPENDENCY-GRAPH.md), [DATA-FLOW.md](DATA-FLOW.md) and the gaps tables.
4. When the design changes for a traceability row (for example a new owner for the Operator UX cluster), update the row and its gap in the same pull request.
5. When `decisions/RATIFY-ADR-203.md` is added, update the ADR table above.
6. Security findings never go into these files; they go to private advisories (EI15).

## Current state

At 0cb927e eApps holds the catalog ([`data/apps.json`](../../data/apps.json)) with its schema and validator, a GitHub Pages storefront, a C11/LVGL suite whose launcher is a placeholder ([`apps/suite/suite.c`](../../apps/suite/suite.c)), Firebase-backed Flutter service apps, web apps, per-platform scaffolds, and copies of eDB, eBrowser and eOffice under [`desktop-apps/`](../../desktop-apps) and [`extensions/`](../../extensions). It has no `decisions/` directory, and no contract index row names it. Of the design responsibilities placed on it, the catalog is partial and the Operator UX cluster, V1037, S2-26 and K05 are not implemented.

## Target state (v10.2.1)

eApps is the optional application catalog and distribution point for compatible signed packages (`architecture.md` ownership table). It consumes eDB, eBrowser and eOffice by pinned reference, its catalog entries carry digest, signature and compatibility fields (EI21, ADR-203 decision 7), it records its ADR-203 reference in `decisions/RATIFY-ADR-203.md`, and each responsibility the annexes give it (Operator UX, V1037, F03, S2-26, S2-27, G01, K05) is either implemented with evidence or reassigned by a design change.

## Gap tracking

Gaps found in the second pass (2026-12-16, design-flow traceability) are in the "Second pass" section of [eApps#106](https://github.com/embeddedos-org/eApps/issues/106); those whose fix belongs in the organisation design are tracked there by EI36 to EI40 in the [ecosystem backlog](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/backlog/ecosystem-backlog.yaml) or by open decisions OD-13 to OD-16 ([open decisions](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/open-decisions.md)). The first-pass gaps are in [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) (one checklist; P1 gaps have their own linked issues).

## Gaps

| Gap | Evidence | Tracked by |
| --- | --- | --- |
| ADR-203 not ratified in this repository | No `decisions/` directory at 0cb927e; ADR-203 ratification row "eApps: `decisions/RATIFY-ADR-203.md` (ref)" | [eApps#103](https://github.com/embeddedos-org/eApps/issues/103) |
| No contract index row for the catalog entry or app package | `contract-index.csv`; [`schemas/app-metadata.schema.json`](../../schemas/app-metadata.schema.json) | [eApps#106](https://github.com/embeddedos-org/eApps/issues/106), EI29 |
| Operator UX cluster and register V1037 name eApps, but `architecture.md` L9 has no operator UI owner, no backlog item allocates them, no flow-matrix row covers a UI feeding the Z2 operator API, and eApps has no operator UI | `component-catalog.md` row "Operator UX"; register V1037; `architecture.md` L9; flow F06, flow F08; [`apps/ehmi/ehmi.c`](../../apps/ehmi/ehmi.c) | tracked in [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| Register F03, S2-26 and S2-27 split package and artifact registry work as "ebuild/eApps" with no backlog item and no split; eApps has no resolver | Register rows; [`scripts/validate_apps.py`](../../scripts/validate_apps.py) | tracked in [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| Register K05 (licence and entitlement inventory) names eApps; the catalog has no licence field | Register K05; [`schemas/app-metadata.schema.json`](../../schemas/app-metadata.schema.json) | tracked in [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| Catalog lists six `health` products from repositories outside the organisation; the design has no catalog admission rule | [`data/apps.json`](../../data/apps.json) `repo` values `HealthKey-Ulta`, `HEALTH-BAND-Neuro` | tracked in [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| Stage 10 names eApps as an owner and asks for forbidden-flow negative tests ("jobs TBD") without saying which of F28 to F34 apply to optional applications | `end-to-end-flow.md` stage 10 row "Evidence and CI lane" | tracked in [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| eos HAL consumer not recorded (EC04 consumers; EI23 callers) | [`port/sdl2/lv_port_disp_sdl2.c`](../../port/sdl2/lv_port_disp_sdl2.c); `contract-index.csv` EC04; backlog EI23 | tracked in [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| `docs/wasm-runtime-integration.md` places an app runtime and app OTA path in eApps, against `architecture.md` and ADR-207 | [`docs/wasm-runtime-integration.md`](../wasm-runtime-integration.md) | tracked in [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| Subsystems with no home in the design: Flutter service apps with Firebase sign-in and Firestore data, `service-apps/`, enterprise templates, SaaS integration folders, the public storefront | [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md) subsections | tracked in [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| eOffice integration copies in `extensions/` are outside the design's vendored-copy count (182 files) | [`extensions/`](../../extensions); merge commit `6e8d178`; `architecture.md` eApps row | tracked in [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| Flutter service apps import `lib/core/` modules that are not tracked | `git ls-files mobile-apps/*/lib/core` (none); 178 import lines | tracked in [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| Kotlin Compose modules, `docs/platform-guide.md` and `weekly.yml` rely on a Gradle root that is not tracked | [`apps/eguard/build.gradle.kts`](../../apps/eguard/build.gradle.kts); [`docs/platform-guide.md`](../platform-guide.md); [`weekly.yml`](../../.github/workflows/weekly.yml) | tracked in [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| Three workflows deploy different artifacts to one GitHub Pages site | [`deploy-marketplace.yml`](../../.github/workflows/deploy-marketplace.yml), [`deploy-pages.yml`](../../.github/workflows/deploy-pages.yml), [`build-web-apps.yml`](../../.github/workflows/build-web-apps.yml) | tracked in [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| Adoption of EC17 status and error codes by application components is not assigned to a backlog item | [ERROR-HANDLING.md](ERROR-HANDLING.md); `contract-index.csv` EC17 | tracked in [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| The adoption-map eApps row lists only EI21, while the backlog lists eApps in `owner_repo` of EI27, EI28, EI32, EI33 and EI35 (see [Backlog items owned](#backlog-items-owned)) | `adoption-map.md` eApps row; `backlog/ecosystem-backlog.yaml` `owner_repo` of those items | tracked in [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
