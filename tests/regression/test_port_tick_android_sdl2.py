"""The Android and SDL2 ports must give LVGL a clock (stub headers, no SDK)."""
import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
CC = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")

pytestmark = pytest.mark.skipif(
    CC is None or os.name == "nt", reason="needs a POSIX C compiler")

ANDROID = r'''
#include <stdio.h>
#include "lvgl.h"
#include <android/looper.h>
#include <android/log.h>
#include <android_native_app_glue.h>

struct AInputEvent { int32_t type; };
extern void android_main(struct android_app *app);
static struct android_app app;
static int polls;
static void step(void);

int __android_log_print(int p, const char *t, const char *f, ...) { (void)p; (void)t; (void)f; return 0; }
static void process(struct android_app *a, struct android_poll_source *s) { (void)a; (void)s; step(); }
static struct android_poll_source source = { 0, &app, process };
int ALooper_pollAll(int t, int *fd, int *ev, void **data) {
    (void)t; (void)fd; (void)ev;
    if (++polls % 2 == 0) return -3; /* ALOOPER_POLL_TIMEOUT */
    *data = &source;
    return 0;
}
void lv_init(void) { }
void lv_deinit(void) { }
void lv_port_disp_android_init(void) { }
void lv_port_disp_android_deinit(void) { }
void lv_port_indev_android_init(void) { }
void lv_port_indev_android_deinit(void) { }
void eapps_suite_init(void) { }

static uint32_t (*tick)(void);
uint32_t eapps_tick_get_ms(void) { return 1234; }
void lv_tick_set_cb(uint32_t (*cb)(void)) { tick = cb; }
uint32_t lv_timer_handler(void) { return 5; }
lv_obj_t *lv_screen_active(void) { return NULL; }
void lv_obj_invalidate(const lv_obj_t *obj) { (void)obj; }
void lv_port_indev_android_process_event(AInputEvent *e) { (void)e; }
void lv_port_disp_android_set_window(ANativeWindow *w) { (void)w; }
int32_t AInputEvent_getType(const AInputEvent *e) { return e->type; }
static void step(void) { app.destroyRequested = 1; }
int main(void) {
    android_main(&app);
    printf("tick=%u\n", tick ? (unsigned)tick() : 0u);
    return 0;
}
'''

SDL2 = r'''
#include <stdio.h>
#include "lvgl.h"
#include <SDL2/SDL.h>

static uint32_t (*tick)(void);
uint32_t eapps_tick_get_ms(void) { return 1234; }
void lv_tick_set_cb(uint32_t (*cb)(void)) { tick = cb; }
void lv_init(void) { }
void lv_deinit(void) { }
uint32_t lv_timer_handler(void) { return 5; }
int eos_backend_sdl2_register(void) { return 0; }
void lv_port_disp_sdl2_init(void) { }
void lv_port_disp_sdl2_deinit(void) { }
void lv_port_indev_sdl2_init(void) { }
void lv_port_indev_sdl2_deinit(void) { }
void eapps_suite_init(void) { }
int SDL_PollEvent(SDL_Event *e) { e->type = SDL_QUIT; static int n; return n++ == 0; }
void SDL_Delay(uint32_t ms) { (void)ms; }
void SDL_Quit(void) { printf("tick=%u\n", tick ? (unsigned)tick() : 0u); }
'''

def build(tmp_path, harness, *args):
    """Compile the harness with the repository files in args."""
    source = tmp_path / "harness.c"
    source.write_text(harness)
    exe = tmp_path / "harness"
    done = subprocess.run(
        [CC, "-Wall", "-Wextra", "-Werror=implicit-function-declaration", str(source),
         *map(str, args), "-o", str(exe)],
        capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    return exe


def run(exe):
    done = subprocess.run([str(exe)], capture_output=True, text=True, timeout=60)
    assert done.returncode == 0, done.stderr
    return done.stdout.split("\n")[:-1]


def test_android_port_sets_the_tick_source(tmp_path):
    exe = build(tmp_path, ANDROID, "-I", ROOT / "tests/regression/stubs/android", ROOT / "port/android/main_android.c")
    assert run(exe) == ["tick=1234"]


def test_sdl2_port_sets_the_tick_source(tmp_path):
    # SDL and the eos HAL are not installed on the CI runner. The port's main
    # needs only these few declarations from them.
    (tmp_path / "SDL2").mkdir()
    (tmp_path / "SDL2/SDL.h").write_text(
        "#include <stdint.h>\n"
        "#define SDL_QUIT 0x100\n"
        "typedef struct { uint32_t type; } SDL_Event;\n"
        "int SDL_PollEvent(SDL_Event *e);\n"
        "void SDL_Delay(uint32_t ms);\n"
        "void SDL_Quit(void);\n")
    (tmp_path / "eos").mkdir()
    (tmp_path / "eos/hal_extended.h").write_text("")
    exe = build(tmp_path, SDL2, "-I", tmp_path, "-I", ROOT / "tests/regression/stubs/android",
                ROOT / "port/sdl2/main_sdl2.c")
    assert "tick=1234" in run(exe)
