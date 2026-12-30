# eApps: Security architecture

- Status: Proposed
- Last verified against: master at 0cb927e
- Organisation design: EoS v10.2.1 (`.github/docs/ecosystem/`)

This file describes assets, trust boundaries, zones and controls. It does not assess the strength of any control.

## Assets

| Asset | Where it lives | Why it matters |
| --- | --- | --- |
| Catalog | [`data/apps.json`](../../data/apps.json) and its GitHub Pages copy | Tells users what to download and from where |
| Catalog schema and capability vocabulary | [`schemas/`](../../schemas) | Define what an entry and an AI capability declaration may contain |
| Release assets and update manifests | GitHub Releases; [`updates/`](../../updates) | Binaries and auto-update pointers for extensions |
| Prebuilt packages | [`dist/`](../../dist) | Packages distributed from the repository |
| Storefront and project site | [`index.html`](../../index.html), [`js/`](../../js), [`css/`](../../css), [`docs/site/`](../site) | Public web pages on one GitHub Pages site |
| Source code and workflows | Whole repository; [`.github/workflows/`](../../.github/workflows) | Build and release definitions |
| Workflow credentials | Repository secrets referenced by workflows (names only; values are not in the repository) | Allow release, signing, store publishing and cross-repository dispatch |
| User data handled by native apps | Per-app preference files ([`core/storage/src/prefs.c`](../../core/storage/src/prefs.c)); network settings handled by eWiFi ([`apps/ewifi/`](../../apps/ewifi)); chat content sent by eBot ([`apps/ebot/`](../../apps/ebot)) | Personal data on the user's device |
| User data handled by web apps | Browser `localStorage` (for example [`web-apps/enote/index.html`](../../web-apps/enote/index.html)) | Personal data in the browser |
| User accounts and records of the Flutter service apps | Firebase Authentication and Cloud Firestore projects named in [`service-apps/firebase.json`](../../service-apps/firebase.json) and the `mobile-apps/*/firebase.json` files | Identity and personal records held by a third-party service |

## Trust boundaries and zones (ADR-207)

ADR-207 keeps seven trust zones (glossary: Z0 device controller and protection, Z1 identity, policy, keys and audit, Z2 local services, Z3 model workers, apps, agents and parsers, Z4 maintenance updater and factory provisioning, Z5 engineering, CI, simulation and offline signing, Z6 site, fleet and cloud). `diagrams/06-runtime.mmd` shows the gateway with Z1 to Z4 as distinct identities and the device with Z0; it does not draw applications. `diagrams/04-hardware-authorization.mmd` concerns hardware generation and places nothing on eApps.

| Zone or boundary | eApps element | Source |
| --- | --- | --- |
| Z5 (engineering, CI, simulation and offline signing) | GitHub Actions workflows that build, test, release and deploy | [`.github/workflows/`](../../.github/workflows) |
| Public web (not a zone in the design) | GitHub Pages storefront, project site, web apps and release downloads, reached by anonymous visitors | [`deploy-marketplace.yml`](../../.github/workflows/deploy-marketplace.yml), [`deploy-pages.yml`](../../.github/workflows/deploy-pages.yml), [`build-web-apps.yml`](../../.github/workflows/build-web-apps.yml) |
| Z3 (apps) | Native, web, mobile and extension apps when they run on a device or host | Glossary; `end-to-end-flow.md` stage 10 |
| Third-party cloud (not a zone in the design) | Firebase services used by the Flutter service apps | [`mobile-apps/eserviceapps/pubspec.yaml`](../../mobile-apps/eserviceapps/pubspec.yaml) |
| Z2 operator API (eos-apid) | Not in eApps. The catalog places Operator UX in "gateway UI/eApps"; no eApps component calls the operator API | `component-catalog.md`; `architecture.md` L9 |
| Z1 (identity, policy, keys, audit) | Not in eApps. Identity belongs to eSec; apps that need it must use eSec (target) | ADR-207 decisions 3 and 8 |
| Z0, Z4, Z6 | Not in eApps. eApps does not own boot, init, device programming, maintenance or fleet administration | `architecture.md` eApps row |

```mermaid
flowchart LR
  subgraph Z5["Z5: engineering and CI (GitHub Actions)"]
    ci["ci.yml, codeql.yml, scorecard.yml"]
    rel["release.yml, release-app.yml and other release files"]
  end
  subgraph WEB["Public web (no zone in the design)"]
    pages["GitHub Pages: storefront, site, web apps"]
    dl["Release downloads"]
  end
  subgraph CLOUD["Third-party cloud (no zone in the design)"]
    fb["Firebase Auth and Firestore"]
  end
  subgraph Z3["Z3: apps on a device or host"]
    app["eApps native, web and extension apps"]
    flut["Flutter service apps"]
  end
  subgraph Z1["Z1: identity, policy, keys, audit (eSec, target)"]
    sec["eSec"]
  end
  subgraph Z0["Z0: controller and outputs"]
    out["Outputs and drivers"]
  end
  subgraph Z4["Z4: maintenance updater"]
    upd["Activation and slot write"]
  end
  rel -->|"publishes"| dl
  ci -->|"deploy workflows"| pages
  pages -->|"links"| dl
  dl -->|"user installs"| app
  flut --> fb
  app -.->|"target: identity and permission decisions"| sec
  app -.-x|"flow F28 DENY"| out
  app -.-x|"flow F29 DENY"| sec
  app -.-x|"flow F30 DENY"| upd
```

## Forbidden flows eApps must deny

The flow matrix defines F28 to F34 as forbidden flows. These are required controls for eApps, stated generically. Stage 10 of the end-to-end flow names eApps among its owning repositories and asks for "negative tests for every forbidden flow F28 to F34" in owners' `ci.yml` ("jobs TBD").

| Flow | Rule (flow matrix) | Applies to eApps | Required control |
| --- | --- | --- | --- |
| flow F28 | Z3 any to Z0 output or driver: DENY; direct access negative test | Yes: apps are Z3 | No app reaches a Z0 output or driver directly; requests go through the Z2 restricted path (ADR-207 decision 2) |
| flow F29 | Z3 any to Z1 key export or audit delete: DENY; no raw keys or audit deletion | Yes | Apps receive no raw keys and cannot delete audit records (ADR-207, ADR-205) |
| flow F30 | Z2 ordinary or Z3 any to Z4 activation or slot write: DENY; no maintenance access without separate role | Yes | Apps and any app runtime have no maintenance role; updates go through Z4 with separate approval (flow F18) |
| flow F31 | Z5 coding agent or CI identity to Z5 production signing key: DENY; self-sign or self-approve rejected | Yes: eApps workflows run in Z5 | Production signing is held by an independent signer reached through reviewed release intake (flow F24, flow F25; ADR-205; OD-11, EI27) |
| flow F32 | Z6 cloud or fleet to Z0 actuator: DENY | No: eApps has no fleet path | Not applicable |
| flow F33 | Z3 model worker to arbitrary network or device node: DENY unless an explicit provider contract exists | No: eApps holds no model worker; eBot is a client of an eAI server | Not applicable; eBot's server API needs a contract row (EI29) |
| flow F34 | MQTT any topic to Z0 raw actuation: DENY without authenticated ingress checks | No: no MQTT client in eApps (`git grep -i mqtt` finds nothing) | Not applicable |

## Identities, keys and signing (ADR-205)

- `release.yml` requests `id-token: write` and contains a step that signs release archives with Sigstore cosign (keyless) and attaches `.sig.bundle` files ([`.github/workflows/release.yml`](../../.github/workflows/release.yml)). No release at 0cb927e carries these files (see [DATA-FLOW.md](DATA-FLOW.md)).
- [`.github/workflows/build-mobile.yml`](../../.github/workflows/build-mobile.yml) contains an APK signing step that uses `jarsigner` with key material supplied through repository secrets.
- Catalog entries carry no signature or digest; the schema has no field for them ([`schemas/app-metadata.schema.json`](../../schemas/app-metadata.schema.json)).
- [`docs/ai-capability-permissions.md`](../ai-capability-permissions.md) describes a signed capability envelope checked by an installer and OS loader; [`docs/wasm-runtime-integration.md`](../wasm-runtime-integration.md) describes an app runtime that verifies it. Neither component is in this repository, and the design names no owner for them (EI32).
- Identity for the Flutter service apps comes from Firebase Authentication, and [`shared/js/auth.js`](../../shared/js/auth.js) defines a login client; ADR-207 decision 8 delegates identity to eSec in EoS profiles.

## Supply-chain controls

| Control | Path |
| --- | --- |
| CodeQL code scanning for C/C++ and JavaScript/TypeScript | [`.github/workflows/codeql.yml`](../../.github/workflows/codeql.yml), [`.github/codeql/codeql-config.yml`](../../.github/codeql/codeql-config.yml) |
| OpenSSF Scorecard | [`.github/workflows/scorecard.yml`](../../.github/workflows/scorecard.yml) (`permissions: read-all`) |
| Read-only default token in CI | [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml) `permissions: contents: read` |
| Sanitizer build and tests (ASan, UBSan) | [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml) job `sanitize` |
| Release no-overwrite check | [`.github/workflows/release.yml`](../../.github/workflows/release.yml) step "Check release does not already exist" |
| Checksums and SBOM files on suite releases | [`.github/workflows/release.yml`](../../.github/workflows/release.yml) (SBOM content is fixed text; see [DEPENDENCY-GRAPH.md](DEPENDENCY-GRAPH.md)) |
| Commit-pinned organisation reusable workflow | [`.github/workflows/linked-issue.yml`](../../.github/workflows/linked-issue.yml) (`linked-issue-policy.yml@9c70a24`) |
| Linked-issue check on pull requests | [`.github/workflows/linked-issue.yml`](../../.github/workflows/linked-issue.yml) |

## Controls present today

| Control | Path |
| --- | --- |
| Code owners, including a security team for eight app folders, `core/network/` and `SECURITY.md` | [`CODEOWNERS`](../../CODEOWNERS) |
| Disclosure policy with private reporting through GitHub Security Advisories | [`SECURITY.md`](../../SECURITY.md) |
| Engineering security standard | [`SECURITY-STANDARDS.md`](../../SECURITY-STANDARDS.md) |
| Recommended branch protection settings (documented; the live settings are not verified here) | [`.github/BRANCH_PROTECTION.md`](../../.github/BRANCH_PROTECTION.md) |
| Fail-closed AI capability vocabulary: unknown capability names fail catalog validation | [`scripts/validate_apps.py`](../../scripts/validate_apps.py), [`schemas/ai-capabilities.registry.json`](../../schemas/ai-capabilities.registry.json), [`tests/test_app_metadata.py`](../../tests/test_app_metadata.py) |
| Strict catalog version format; tag versions checked before they are written | [`scripts/validate_apps.py`](../../scripts/validate_apps.py) `VERSION_RE`; [`.github/workflows/release-app.yml`](../../.github/workflows/release-app.yml) job `parse-tag` |
| eWiFi shell-argument handling helper, with unit tests | [`apps/ewifi/ewifi_shellsafe.c`](../../apps/ewifi/ewifi_shellsafe.c), [`tests/test_ewifi_shellsafe.c`](../../tests/test_ewifi_shellsafe.c) |
| Browser-extension permission declarations | Manifest V3 `permissions` in each [`browser-extensions/*/manifest.json`](../../browser-extensions/ebot/manifest.json) |

## Controls the design requires

These are design requirements, stated generically:

- Every catalog entry names an artifact with a digest, a signature and compatibility fields, and the storefront and installers rely on those fields (EI21, EI32; ADR-203 decision 7).
- Signing happens only on the release path, separated from drafting and from untrusted CI, and the signature binds the exact artifact and its evidence (ADR-205; flow F24, flow F25; flow F31 denied).
- Applications run in Z3 with per-app permissions; no app has a direct path to device control, maintenance or signing authority, and identity, policy and audit decisions come from Z1 owners (ADR-207; flows F28, F29, F30 denied).
- Isolation claims for any app runtime need MPU, MMU, IOMMU, ACL or equivalent enforcement plus tests (ADR-207 decision 10).
- No repository-local identity authority is used in an EoS profile (ADR-207 decision 8).
- Apps keep user secrets and personal records only through a platform or Z1 key and data service with reviewed access rules, and any protection a document claims for app data is backed by enforcement and tests (ADR-207 decisions 8 and 10; EI16).
- Components consumed from other repositories are pinned by commit and digest, not copied (ADR-203; EI21).
- All CI lanes run in allowlisted workflow files behind the organisation workflow guard and approval gate (EI18), with third-party actions pinned to immutable references (end-to-end flow, stage 7).
- Owners of stage 10 keep negative tests for the forbidden flows that apply to them in `ci.yml` (end-to-end flow, stage 10).
- A component with an open private P0 or P1 security finding stays out of every profile until the finding is fixed or owner-accepted (ADR-207 decision 9).

Open security findings are tracked through private security advisories (backlog item EI15); this document does not describe them.

## Current state

eApps has repository-level controls (code owners, disclosure policy, CodeQL, Scorecard, read-only CI token, sanitizer job, fail-closed capability vocabulary, one commit-pinned reusable workflow) and a release workflow with checksum, SBOM and signing steps. No signed release artifact exists yet, the catalog carries no integrity fields, copies of other components sit in [`desktop-apps/`](../../desktop-apps) and [`extensions/`](../../extensions), the public storefront and the Firebase-backed service apps sit outside the zone model, and no job holds forbidden-flow negative tests.

## Target state (v10.2.1)

eApps distributes only signed, compatible packages whose entries are verifiable from the catalog (EI21, EI32, ADR-205); apps are Z3 workloads that rely on eSec for identity and permissions and deny flows F28 to F30 (ADR-207); its release identity never reaches a production signing key (flow F31); dependencies are pinned (ADR-203); CI runs under the organisation guard and approval gate (EI18).

## Gaps that are not security findings

| Gap | Evidence | Tracked by |
| --- | --- | --- |
| Catalog has no digest, signature or compatibility fields | [`schemas/app-metadata.schema.json`](../../schemas/app-metadata.schema.json) | EI21 |
| CI does not use the organisation workflow guard and approval gate | [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml) | EI18; [eApps#101](https://github.com/embeddedos-org/eApps/issues/101) |
| The installer, envelope signing and permission enforcement described in the capability design note have no owning repository in the v10.2.1 design | [`docs/ai-capability-permissions.md`](../ai-capability-permissions.md) "Runtime binding"; `architecture.md` ownership table | [eApps#106](https://github.com/embeddedos-org/eApps/issues/106), EI32 |
| An in-repo design note places an app runtime and app update path in eApps, which `architecture.md` and ADR-207 do not | [`docs/wasm-runtime-integration.md`](../wasm-runtime-integration.md) | tracked in [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| Identity helper in shared JS overlaps the eSec identity role | [`shared/js/auth.js`](../../shared/js/auth.js) | EI33 |
| Flutter service apps and the public storefront have no zone in the design | [`mobile-apps/eserviceapps/pubspec.yaml`](../../mobile-apps/eserviceapps/pubspec.yaml); [`deploy-marketplace.yml`](../../.github/workflows/deploy-marketplace.yml) | tracked in [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
| Stage 10 does not say which forbidden flows apply to optional applications, and its evidence lane is "jobs TBD" | `end-to-end-flow.md` stage 10 | tracked in [eApps#106](https://github.com/embeddedos-org/eApps/issues/106) |
