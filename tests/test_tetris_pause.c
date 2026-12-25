// SPDX-License-Identifier: MIT
// Native Tetris: the falling piece stops while the app is hidden and carries
// on when it is shown again. The app's .c file is included so the test can
// read its static state; it runs on a headless LVGL display whose tick the
// test advances.
#include "eapps_test.h"
#include "../apps/tetris/tetris.c"

static uint8_t fb[480 * 320 * 2];
static uint32_t tick_ms;

static void flush_cb(lv_display_t *d, const lv_area_t *a, uint8_t *px) {
    (void)a; (void)px;
    lv_display_flush_ready(d);
}
static uint32_t tick_cb(void) { return tick_ms; }

/* Let ms of time pass in 50 ms steps, running LVGL's timers as it goes. */
static void run_for(uint32_t ms) {
    for (uint32_t t = 0; t < ms; t += 50) { tick_ms += 50; lv_timer_handler(); }
}

int main(void) {
    lv_init();
    lv_tick_set_cb(tick_cb);
    lv_display_t *disp = lv_display_create(480, 320);
    lv_display_set_flush_cb(disp, flush_cb);
    lv_display_set_buffers(disp, fb, NULL, sizeof(fb), LV_DISPLAY_RENDER_MODE_PARTIAL);

    TEST_SUITE("Tetris - pause while hidden");
    ASSERT_TRUE(tetris_lifecycle.init(lv_screen_active()), "tetris_init returns true");
    tetris_lifecycle.on_show();
    run_for(1200);
    ASSERT_EQ(ctx.py, 2, "the piece falls two rows in 1.2 s while shown");

    tetris_lifecycle.on_hide();
    int py = ctx.py, score = ctx.score;
    run_for(5000);
    ASSERT_EQ(ctx.py, py, "the piece does not fall while the app is hidden");
    ASSERT_EQ(ctx.score, score, "the score does not change while the app is hidden");

    tetris_lifecycle.on_show();
    run_for(1000);
    ASSERT_EQ(ctx.py, py + 2, "the piece falls again once the app is shown");

    tetris_lifecycle.deinit();
    TEST_EXIT();
}
