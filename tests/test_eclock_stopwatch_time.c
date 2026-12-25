// SPDX-License-Identifier: MIT
// eClock (native): the stopwatch adds the time that really passed between
// timer calls. It used to add a fixed 100 ms per call, but LVGL runs a timer
// late whenever the loop is busy (and restarts its period from the late
// call), so the stopwatch fell behind the real time. The test #includes
// eclock.c to reach its state and drives LVGL's tick by hand.
#include "eapps_test.h"
#include "lvgl.h"
#include "eclock.c"

#define HL_W 480
#define HL_H 320
static uint8_t hl_fb[HL_W * HL_H * 4];
static uint32_t hl_tick;
static void hl_flush(lv_display_t *d, const lv_area_t *a, uint8_t *px) {
    (void)a; (void)px;
    lv_display_flush_ready(d);
}
static uint32_t hl_tick_cb(void) { return hl_tick; }

/* Run the LVGL loop for `total` ms, one lv_timer_handler() call per `step` ms. */
static void run_loop(uint32_t total, uint32_t step) {
    for (uint32_t t = 0; t < total; t += step) {
        hl_tick += step;
        lv_timer_handler();
    }
}

static void check_run(uint32_t step, const char *what) {
    lv_obj_t *parent = lv_obj_create(lv_screen_active());
    lv_obj_set_size(parent, HL_W, HL_H);
    ASSERT_TRUE(eclock_lifecycle.init(parent), "init succeeds");
    lv_timer_handler();
    ctx.sw_running = true; /* what the Start Stopwatch button does */
    run_loop(1300, step);
    ctx.sw_running = false;

    char msg[128];
    snprintf(msg, sizeof(msg), "%s: 1300 ms of real time shows as 1300 ms (got %lu)",
             what, (unsigned long)ctx.sw_ms);
    ASSERT_EQ(ctx.sw_ms, 1300, msg);
    snprintf(msg, sizeof(msg), "%s: label reads 00:01.300 (got \"%s\")",
             what, lv_label_get_text(ctx.label_sw));
    ASSERT_TRUE(strcmp(lv_label_get_text(ctx.label_sw), "00:01.300") == 0, msg);

    eclock_lifecycle.deinit();
    lv_obj_delete(parent);
}

int main(void) {
    lv_init();
    lv_tick_set_cb(hl_tick_cb);
    lv_display_t *d = lv_display_create(HL_W, HL_H);
    lv_display_set_flush_cb(d, hl_flush);
    lv_display_set_buffers(d, hl_fb, NULL, sizeof(hl_fb), LV_DISPLAY_RENDER_MODE_PARTIAL);

    TEST_SUITE("eclock stopwatch keeps real time");
    check_run(5, "loop every 5 ms");
    check_run(130, "busy loop, every 130 ms");
    check_run(325, "busy loop, every 325 ms");
    TEST_EXIT();
}
