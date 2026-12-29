// SPDX-License-Identifier: MIT
// eGuard: the session timer must show real time, not the number of timer calls.
#include "eapps_test.h"
#include "headless_lvgl.h"
// Included to reach the app's state and to build in every category configuration.
#include "../../apps/eguard/eguard.c"

static void run(uint32_t step_ms, int steps) {
    for (int i = 0; i < steps; i++) {
        hl_ms += step_ms;
        lv_timer_handler();
    }
}
static void press(void) { lv_obj_send_event(s.btn_toggle, LV_EVENT_CLICKED, NULL); }

int main(void) {
    lv_obj_t *scr = hl_start();
    TEST_SUITE("eGuard elapsed time");
    eguard_lifecycle.init(scr);
    run(5, 199);
    press();
    run(5, 2);
    ASSERT_STR_EQ(lv_label_get_text(s.lbl_timer), "00:00:00", "10 ms after Start");
    run(5, 400);
    ASSERT_STR_EQ(lv_label_get_text(s.lbl_timer), "00:00:02", "2 s after Start");
    press();
    ASSERT_STR_EQ(lv_label_get_text(s.lbl_timer), "00:00:00", "Stop clears the timer");
    run(1000, 10);
    press();
    run(1900, 6);
    ASSERT_STR_EQ(lv_label_get_text(s.lbl_timer), "00:00:11", "11.4 s with a busy UI");
    run(60000, 61);
    ASSERT_STR_EQ(lv_label_get_text(s.lbl_timer), "01:01:11", "minutes and hours");
    eguard_lifecycle.deinit();
    TEST_EXIT();
}
