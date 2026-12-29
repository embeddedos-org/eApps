"""The Android port must hand the native window to its display driver (stub headers, no NDK)."""
import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
CC = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")

pytestmark = pytest.mark.skipif(
    CC is None or os.name == "nt", reason="needs a POSIX C compiler")

HARNESS = r'''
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

static int window;
uint32_t eapps_tick_get_ms(void) { return 0; }
void lv_tick_set_cb(uint32_t (*cb)(void)) { (void)cb; }
uint32_t lv_timer_handler(void) { return 5; }
lv_obj_t *lv_screen_active(void) { return NULL; }
void lv_obj_invalidate(const lv_obj_t *obj) { (void)obj; puts("redraw"); }
void lv_port_indev_android_process_event(AInputEvent *e) { (void)e; }
int32_t AInputEvent_getType(const AInputEvent *e) { return e->type; }
void lv_port_disp_android_set_window(ANativeWindow *w) {
    puts(w == NULL ? "window NULL" : w == (ANativeWindow *)&window ? "window set" : "window unknown");
}
static void step(void) {
    static int n;
    n++;
    if (n == 1) { app.window = (ANativeWindow *)&window; app.onAppCmd(&app, APP_CMD_INIT_WINDOW); }
    if (n == 2) app.onAppCmd(&app, APP_CMD_TERM_WINDOW); /* app.window is still set here */
    if (n == 3) app.destroyRequested = 1;
}
int main(void) { android_main(&app); return 0; }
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


def test_window_is_attached_and_detached(tmp_path):
    exe = build(tmp_path, HARNESS, "-I", ROOT / "tests/regression/stubs/android", ROOT / "port/android/main_android.c")
    assert run(exe) == ["window set", "redraw", "window NULL"]
