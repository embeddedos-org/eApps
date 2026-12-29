"""The Android display driver must copy RGB565 pixels unchanged (stub headers, no NDK)."""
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
#include <string.h>
#include "lvgl.h"
#include <android/native_window.h>

#define STRIDE 832 /* wider than the 800 pixel display, as on real devices */
extern void lv_port_disp_android_init(void);
extern void lv_port_disp_android_set_window(ANativeWindow *window);
static lv_display_flush_cb_t flush;
static int32_t format;
static uint16_t screen[STRIDE * 480 * 2];
static int dummy;

lv_display_t *lv_display_create(int32_t w, int32_t h) { (void)w; (void)h; return (lv_display_t *)&dummy; }
void lv_display_delete(lv_display_t *d) { (void)d; }
void lv_display_set_buffers(lv_display_t *d, void *a, void *b, uint32_t s, lv_display_render_mode_t m) {
    (void)d; (void)a; (void)b; (void)s; (void)m;
}
void lv_display_set_flush_cb(lv_display_t *d, lv_display_flush_cb_t cb) { (void)d; flush = cb; }
void lv_display_flush_ready(lv_display_t *d) { (void)d; }
int32_t ANativeWindow_setBuffersGeometry(ANativeWindow *w, int32_t x, int32_t y, int32_t f) {
    (void)w; (void)x; (void)y; format = f; return 0;
}
int32_t ANativeWindow_lock(ANativeWindow *w, ANativeWindow_Buffer *b, ARect *r) {
    (void)w; (void)r;
    b->width = 800; b->height = 480; b->stride = STRIDE; b->format = format; b->bits = screen;
    return 0;
}
int32_t ANativeWindow_unlockAndPost(ANativeWindow *w) { (void)w; return 0; }

int main(void) {
    enum { W = 30, H = 4, X = 10, Y = 20 };
    /* The pixels past W * H must not be read: they would show up on screen. */
    static uint16_t px[W * H * 2];
    for (int i = 0; i < W * H * 2; i++) px[i] = i < W * H ? (uint16_t)(i + 1) : 0xDEAD;
    lv_area_t area = { X, Y, X + W - 1, Y + H - 1 };
    int wrong = 0, set = 0, past_end = 0;

    lv_port_disp_android_init();
    lv_port_disp_android_set_window((ANativeWindow *)&dummy);
    flush((lv_display_t *)&dummy, &area, (uint8_t *)px);
    for (int y = 0; y < H; y++)
        for (int x = 0; x < W; x++) wrong += screen[(Y + y) * STRIDE + X + x] != px[y * W + x];
    for (int i = 0; i < STRIDE * 480 * 2; i++) { set += screen[i] != 0; past_end += screen[i] == 0xDEAD; }
    printf("format=%d wrong=%d set=%d past_end=%d\n", (int)format, wrong, set, past_end);
    return 0;
}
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


def test_pixels_reach_the_window_unchanged(tmp_path):
    exe = build(tmp_path, HARNESS, "-I", ROOT / "tests/regression/stubs/android",
                ROOT / "port/android/lv_port_disp_android.c")
    # format 4 is WINDOW_FORMAT_RGB_565; 120 = the 30 x 4 pixels that were sent
    assert run(exe) == ["format=4 wrong=0 set=120 past_end=0"]
