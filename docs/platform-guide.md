# eApps Platform Guide

The native apps (`apps/`, `core/`, `port/`) are C11 with LVGL and are built with CMake. There is
no Gradle build in this repository. The web apps in `web-apps/` are static HTML and need no build;
see [web-apps/README.md](../web-apps/README.md).

## Requirements

| Need | Why |
|------|-----|
| CMake 3.14 or newer | `cmake_minimum_required(VERSION 3.14)` in `CMakeLists.txt` |
| A C11 compiler | `CMAKE_C_STANDARD 11` |
| Network access at configure time | `extern/lvgl` is not checked in, so CMake downloads LVGL `release/v9.2` with `FetchContent` |
| SDL2 (`libsdl2-dev` on Debian/Ubuntu, `brew install sdl2` on macOS) | Only for the desktop display/input port (`port/sdl2`) |
| An `eos` checkout | Only for the SDL2 and EoS ports, which include `<eos/hal_extended.h>`; see [Executables](#executables) |

## Build and test (desktop)

```bash
git clone https://github.com/embeddedos-org/eApps.git
cd eApps

cmake -S . -B build -DCMAKE_BUILD_TYPE=Debug -DBUILD_TESTING=ON
cmake --build build -j
ctest --test-dir build --output-on-failure
```

This builds the core libraries, every app as a static library, and the C unit tests listed in
`tests/CMakeLists.txt`. If a sibling `../eos` checkout exists, configure with
`-DEAPPS_EOS_ROOT=/nonexistent` for now; see [Executables](#executables).

### Options

All `ON` by default except `EAPPS_BUILD_STANDALONE`:

| Option | Builds |
|--------|--------|
| `EAPPS_BUILD_PRODUCTIVITY` | ecal, enote, econverter, ebuffer, efiles, ecleaner, eclock, etools, etimer, epdf, ezip, eviewer, esession |
| `EAPPS_BUILD_MEDIA` | emusic, evideo, egallery, eplay, epaint |
| `EAPPS_BUILD_GAMES` | snake, tetris, minesweeper, dice, erunner, esurfer, echess, ebirds, eslice, eblocks, ecrush |
| `EAPPS_BUILD_CONNECTIVITY` | eftp, eserial, essh, evnc, etunnel, echat, eremote, ewifi, etrack |
| `EAPPS_BUILD_SECURITY` | evpn, eguard, evirustower, ebot |
| `EAPPS_BUILD_WEB` | eweb |
| `EAPPS_BUILD_SUITE` | the suite (`apps/suite`) |
| `EAPPS_BUILD_STANDALONE` | one `<app>_standalone` executable per app (needs the port layer) |

`ehmi` and `esettings` are always built. Example, games only:

```bash
cmake -S . -B build -DEAPPS_BUILD_PRODUCTIVITY=OFF -DEAPPS_BUILD_MEDIA=OFF \
  -DEAPPS_BUILD_CONNECTIVITY=OFF -DEAPPS_BUILD_SECURITY=OFF -DEAPPS_BUILD_WEB=OFF \
  -DEAPPS_BUILD_SUITE=OFF
```

### Executables

The suite launcher `eapps_suite` and the `<app>_standalone` executables are only created when
the port layer (`eapps_port`) is built. For the desktop (SDL2) and EoS ports, `port/CMakeLists.txt`
needs SDL2 (desktop only) and `<eos/hal_extended.h>`, which it looks for under
`EAPPS_EOS_ROOT/hal/include`. `EAPPS_EOS_ROOT` defaults to `../eos`, a sibling checkout of the
`eos` repository. If the header is not found, configure prints `Skipping eapps_port: ...` and the
build produces libraries and tests only.

The port layer does not build yet: with an `eos` checkout present the build stops at
`'eos/eos_config.h' file not found`
([#203](https://github.com/embeddedos-org/eApps/issues/203)), and the SDL2 port does not link
([#180](https://github.com/embeddedos-org/eApps/issues/180)). Until those are fixed, when a
sibling `../eos` exists, point `EAPPS_EOS_ROOT` at a path without an `eos` checkout to build the
libraries and run the tests:

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Debug -DBUILD_TESTING=ON -DEAPPS_EOS_ROOT=/nonexistent
```

## Other platforms

The platform is chosen at configure time. `CMakeLists.txt` selects EoS when the toolchain file
is `cmake/eos.cmake`, Web when building with Emscripten, and SDL2 (desktop) otherwise.

| Platform | Configure command as used in `.github/workflows/` |
|----------|----------------------------------------------------|
| Web (Emscripten) | `cmake -B build-web -DCMAKE_TOOLCHAIN_FILE=cmake/emscripten.cmake` (`ci-native.yml`), or `emcmake cmake -B build-web` (`nightly.yml`) |
| EoS (cross) | `cmake -B build -DCMAKE_TOOLCHAIN_FILE=cmake/eos.cmake -DCMAKE_C_COMPILER=aarch64-linux-gnu-gcc` (`release-native.yml`; also `arm-linux-gnueabihf-gcc`, `riscv64-linux-gnu-gcc`) |
| Android | `cmake -B build -DCMAKE_TOOLCHAIN_FILE=$ANDROID_NDK_HOME/build/cmake/android.toolchain.cmake -DANDROID_ABI=arm64-v8a -DANDROID_PLATFORM=android-26 -DEAPPS_PLATFORM_ANDROID=ON -DBUILD_TESTING=OFF` (`mobile-test.yml`, NDK r26b) |
| iOS | `cmake -B build -DCMAKE_SYSTEM_NAME=iOS -DCMAKE_OSX_DEPLOYMENT_TARGET=15.0 -DCMAKE_OSX_ARCHITECTURES=arm64 -DEAPPS_PLATFORM_IOS=ON -DBUILD_TESTING=OFF` (`mobile-test.yml`, macOS runner) |
| Android TV | as Android, with `-DEAPPS_PLATFORM_TV=ON` instead of `-DEAPPS_PLATFORM_ANDROID=ON` (`mobile-test.yml`) |

Then build with `cmake --build <dir>`.

`cmake/` also has `android.cmake`, `ios.cmake`, `tv_android.cmake`, `linux.cmake` and
`windows.cmake` toolchain files. No workflow builds with them (`weekly.yml` only checks that
`linux.cmake` and `windows.cmake` exist); the Android, iOS and TV builds above pass their settings
on the command line instead.

## Packaging

CPack settings for NSIS (Windows), DragNDrop `.dmg` (macOS), DEB and RPM are at the end of
`CMakeLists.txt`. Install components are `suite_launcher`, `productivity`, `media`, `games`,
`connectivity`, `security` and `web`.
