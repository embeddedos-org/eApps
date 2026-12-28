# Adding a New App

## Step-by-Step Guide

### 1. Create App Directory

```
apps/<app_id>/
├── <app_id>.h         # Header with extern info/lifecycle
├── <app_id>.c         # Implementation
└── CMakeLists.txt     # Build config
```

### 2. Header File Template

```c
#ifndef EAPPS_APP_<APP_ID>_H
#define EAPPS_APP_<APP_ID>_H
#include "eapps/types.h"
extern const eapps_app_info_t <app_id>_info;
extern const eapps_app_lifecycle_t <app_id>_lifecycle;
#endif
```

### 3. Source File Template

```c
#include "<app_id>.h"
#include <stdbool.h>

static bool <app_id>_init(lv_obj_t *parent) {
    // Create your LVGL UI here using parent as the container
    // Use eapps_card_create(), eapps_button_create(), etc.
    return true;
}

static void <app_id>_deinit(void) {
    // Cleanup resources
}

static void <app_id>_on_show(void) { }
static void <app_id>_on_hide(void) { }

const eapps_app_info_t <app_id>_info = {
    .id = "<app_id>",
    .name = "App Name",
    .icon = "icon",
    .description = "Short description",
    .category = EAPPS_CAT_PRODUCTIVITY,  // or MEDIA, GAMES, etc.
    .version = "2.0.0",
};

const eapps_app_lifecycle_t <app_id>_lifecycle = {
    .init = <app_id>_init,
    .deinit = <app_id>_deinit,
    .on_show = <app_id>_on_show,
    .on_hide = <app_id>_on_hide,
};
```

### 4. CMakeLists.txt

```cmake
add_library(<app_id> STATIC <app_id>.c)
target_include_directories(<app_id> PUBLIC ${CMAKE_CURRENT_SOURCE_DIR})
target_link_libraries(<app_id> PUBLIC eapps_ui)
```

### 5. Add to Root CMakeLists.txt

Add `add_subdirectory(apps/<app_id>)` under the appropriate category flag.

### 6. Link in Suite CMakeLists.txt

Add `<app_id>` to the appropriate `SUITE_LINK_LIBS` list in `apps/suite/CMakeLists.txt`.
If the app builds a `<app_id>_standalone` executable (see `apps/ecal/CMakeLists.txt`), also add
it to the matching `foreach(app ...)` install list in the same file.

### 7. Add to the Lifecycle Test

In `tests/test_app_lifecycle.c`, add the `extern` declarations for `<app_id>_info` and
`<app_id>_lifecycle` and a `CHECK_APP(<app_id>);` line under the app's category `#ifdef`. Add
`<app_id>` to that category's `LIFECYCLE_LIBS` list in `tests/CMakeLists.txt`.

There is no runtime registration step. `apps/suite/suite.c` holds no list of apps, and no app
calls `eapps_registry_register()` (only `tests/test_registry.c` does), so the wiring above is
everything that connects an app to the build.

Not every existing app follows these steps yet, so check them here rather than copy another
app: `ebot` is not in `SUITE_LINK_LIBS`, and `etrack` is built with the connectivity apps but
linked with the productivity apps.
