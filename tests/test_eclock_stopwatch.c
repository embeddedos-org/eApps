// SPDX-License-Identifier: MIT
// eClock (native): the stopwatch button starts and stops the stopwatch.
#include "eapps_test.h"
#include "lv_headless.h"
#include "eclock.c"

static const char *btn_text(void) {
    return lv_label_get_text(lv_obj_get_child(ctx.btn_stopwatch, 0));
}

int main(void) {
    lv_obj_t *scr = lvh_setup();
    TEST_SUITE("eclock stopwatch button");

    ASSERT_TRUE(eclock_lifecycle.init(scr), "init succeeds");
    ASSERT_FALSE(ctx.sw_running, "stopwatch starts stopped");

    lv_obj_send_event(ctx.btn_stopwatch, LV_EVENT_CLICKED, NULL);
    ASSERT_TRUE(ctx.sw_running, "click starts the stopwatch");
    ASSERT_TRUE(strcmp(btn_text(), "Stop Stopwatch") == 0, "button offers Stop while running");

    lvh_advance(2000);
    ASSERT_TRUE(ctx.sw_ms >= 1900 && ctx.sw_ms <= 2000, "about 2 s counted");
    ASSERT_TRUE(strncmp(lv_label_get_text(ctx.label_sw), "00:0", 4) == 0 &&
                strcmp(lv_label_get_text(ctx.label_sw), "00:00.000") != 0,
                "stopwatch label shows the elapsed time");

    lv_obj_send_event(ctx.btn_stopwatch, LV_EVENT_CLICKED, NULL);
    ASSERT_FALSE(ctx.sw_running, "second click stops the stopwatch");
    ASSERT_TRUE(strcmp(btn_text(), "Start Stopwatch") == 0, "button offers Start when stopped");
    uint32_t stopped_at = ctx.sw_ms;
    lvh_advance(1000);
    ASSERT_EQ(ctx.sw_ms, stopped_at, "a stopped stopwatch does not count");

    eclock_lifecycle.deinit();
    TEST_EXIT();
}
