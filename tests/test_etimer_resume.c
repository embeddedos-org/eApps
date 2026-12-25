// SPDX-License-Identifier: MIT
// eTimer: pressing Start or Resume must not take a second off at once.
//
// The app runs on a headless LVGL display with a tick this test controls, and
// is driven only through its lifecycle and a click on its button.
#include "eapps_test.h"
#include "lvgl.h"
#include "etimer.h"

static uint32_t s_now_ms;
static uint32_t fake_tick(void) { return s_now_ms; }

static void flush_cb(lv_display_t *disp, const lv_area_t *area, uint8_t *px) {
    (void)area; (void)px;
    lv_display_flush_ready(disp);
}

static void advance(uint32_t ms) {
    s_now_ms += ms;
    lv_timer_handler();
}

static lv_obj_t *s_time;
static lv_obj_t *s_btn;

static const char *face(void) { return lv_label_get_text(s_time); }
static void press(void) {
    lv_obj_send_event(s_btn, LV_EVENT_CLICKED, NULL);
    lv_timer_handler();
}

int main(void) {
    static uint8_t buf[320 * 24 * 2];
    lv_init();
    lv_tick_set_cb(fake_tick);
    lv_display_t *disp = lv_display_create(320, 240);
    lv_display_set_buffers(disp, buf, NULL, sizeof(buf), LV_DISPLAY_RENDER_MODE_PARTIAL);
    lv_display_set_flush_cb(disp, flush_cb);

    lv_obj_t *scr = lv_screen_active();
    ASSERT_TRUE(etimer_lifecycle.init(scr), "etimer init succeeds");
    s_time = lv_obj_get_child(scr, 0);
    s_btn = lv_obj_get_child(scr, 1);

    TEST_SUITE("eTimer — Start after the app has been open a while");
    advance(10000);
    ASSERT_STR_EQ(face(), "05:00", "face reads 05:00 before Start");
    press();
    ASSERT_STR_EQ(face(), "05:00", "Start does not take a second off at once");
    advance(999);
    ASSERT_STR_EQ(face(), "05:00", "still 05:00 999 ms after Start");
    advance(1);
    ASSERT_STR_EQ(face(), "04:59", "04:59 one second after Start");

    TEST_SUITE("eTimer — Resume after a pause");
    advance(500);
    press(); /* Pause */
    advance(5000);
    press(); /* Resume */
    ASSERT_STR_EQ(face(), "04:59", "Resume does not take a second off at once");
    advance(999);
    ASSERT_STR_EQ(face(), "04:59", "still 04:59 999 ms after Resume");
    advance(1);
    ASSERT_STR_EQ(face(), "04:58", "04:58 one second after Resume");

    etimer_lifecycle.deinit();
    TEST_EXIT();
}
