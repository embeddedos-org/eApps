// SPDX-License-Identifier: MIT
// Native Snake: the snake stops while the app is hidden and carries on when
// it is shown again. The app's .c file is included so the test can read its
// static state; it runs on a headless LVGL display whose tick the test
// advances.
#include "eapps_test.h"
#include "../apps/snake/snake.c"

static uint8_t fb[480 * 320 * 2];
static uint32_t tick_ms;

static void flush_cb(lv_display_t *d, const lv_area_t *a, uint8_t *px) {
    (void)a; (void)px;
    lv_display_flush_ready(d);
}
static uint32_t tick_cb(void) { return tick_ms; }

/* Let ms of time pass in 10 ms steps, running LVGL's timers as it goes. */
static void run_for(uint32_t ms) {
    for (uint32_t t = 0; t < ms; t += 10) { tick_ms += 10; lv_timer_handler(); }
}

int main(void) {
    lv_init();
    lv_tick_set_cb(tick_cb);
    lv_display_t *disp = lv_display_create(480, 320);
    lv_display_set_flush_cb(disp, flush_cb);
    lv_display_set_buffers(disp, fb, NULL, sizeof(fb), LV_DISPLAY_RENDER_MODE_PARTIAL);

    TEST_SUITE("Snake - pause while hidden");
    ASSERT_TRUE(snake_lifecycle.init(lv_screen_active()), "snake_init returns true");
    snake_lifecycle.on_show();
    run_for(320);
    ASSERT_EQ(ctx.body[0].x, 12, "the snake moves two cells in 320 ms while shown");

    snake_lifecycle.on_hide();
    run_for(3000);
    ASSERT_EQ(ctx.body[0].x, 12, "the snake does not move while the app is hidden");
    ASSERT_TRUE(ctx.running, "the snake is still alive after 3 s hidden");

    snake_lifecycle.on_show();
    run_for(310);
    ASSERT_EQ(ctx.body[0].x, 14, "the snake moves again once the app is shown");

    snake_lifecycle.deinit();
    TEST_EXIT();
}
