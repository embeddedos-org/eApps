# 🖥️ Desktop Applications

Native desktop applications built with Electron and C/SDL2.

## Contents

| App | Technology | Platforms | Source |
|---|---|---|---|
| **eOffice Desktop** | Electron + Node.js | Windows, macOS, Linux | `eoffice/` |
| **eBrowser** | C + LVGL/SDL2 | Windows, macOS, Linux, EoS | `ebrowser/` |

EoStudio and EoSim are no longer in this repository: they live in
[embeddedos-org/EoStudio](https://github.com/embeddedos-org/EoStudio) and
[embeddedos-org/EoSim](https://github.com/embeddedos-org/EoSim).

## Origin

| Folder | Merged From |
|---|---|
| `eoffice/` | [embeddedos-org/eOffice → desktop/](https://github.com/embeddedos-org/eOffice/tree/main/desktop) |
| `ebrowser/` | [embeddedos-org/eBrowser](https://github.com/embeddedos-org/eBrowser) |

## Build

```bash
# eOffice Desktop (Electron)
cd eoffice && npm install && npm run build

# eBrowser (C/CMake)
cd ebrowser && mkdir build && cd build && cmake .. && cmake --build .
```

## Release Artifacts

| App | Windows | macOS | Linux |
|---|---|---|---|
| eOffice Desktop | `.exe` installer | `.dmg` | `.AppImage` |
| eBrowser | `.exe` installer | `.dmg` | `.AppImage` |

All releases published to [GitHub Releases](https://github.com/embeddedos-org/eApps/releases), registered in `data/apps.json`, and listed on the **[EoS App Store](https://embeddedos-org.github.io/eApps/)**.

## CI/CD

Automated via `.github/workflows/build-desktop.yml`:
- **eOffice:** Electron Builder → `.exe` `.dmg` `.AppImage` (signed if secrets configured)
- **eBrowser:** CMake → native binaries + WASM via Emscripten

```bash
# Tag to release
git tag eoffice-desktop-v1.1.0 && git push origin eoffice-desktop-v1.1.0
git tag ebrowser-v1.0.0 && git push origin ebrowser-v1.0.0
```
