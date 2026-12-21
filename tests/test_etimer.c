// SPDX-License-Identifier: MIT
// eTimer (native): when a countdown ends the button reads Start again, and
// pressing it starts a fresh countdown from the preset.
#include "eapps_test.h"
#include "lv_headless.h"
#include "etimer.c"

static const char *btn_text(void) {
    return lv_label_get_text(lv_obj_get_child(ctx.btn_start, 0));
}

int main(void) {
    lv_obj_t *scr = lvh_setup();
    TEST_SUITE("etimer restart");

    ASSERT_TRUE(etimer_lifecycle.init(scr), "init succeeds");
    ASSERT_EQ(ctx.remaining_ms, 5 * 60 * 1000, "preset is 5 minutes");
    ctx.remaining_ms = 3000; /* shorten the countdown for the test */

    lv_obj_send_event(ctx.btn_start, LV_EVENT_CLICKED, NULL);
    ASSERT_TRUE(ctx.running, "Start runs the countdown");
    ASSERT_TRUE(strcmp(btn_text(), "Pause") == 0, "button reads Pause while running");

    lvh_advance(5000);
    ASSERT_FALSE(ctx.running, "countdown stopped at zero");
    ASSERT_EQ(ctx.remaining_ms, 0, "nothing left");
    ASSERT_TRUE(strcmp(lv_label_get_text(ctx.lbl_time), "00:00") == 0, "face shows 00:00");
    ASSERT_TRUE(strcmp(btn_text(), "Start") == 0, "button reads Start after the countdown ends");

    lv_obj_send_event(ctx.btn_start, LV_EVENT_CLICKED, NULL);
    ASSERT_TRUE(ctx.running, "pressing Start again runs a countdown");
    ASSERT_TRUE(strcmp(btn_text(), "Pause") == 0, "button reads Pause again");
    ASSERT_TRUE(ctx.remaining_ms >= 299000, "countdown reloaded from the preset");

    lvh_advance(1500);
    ASSERT_TRUE(ctx.running, "still running 1.5 s into the new countdown");
    ASSERT_TRUE(ctx.remaining_ms >= 298000 && ctx.remaining_ms < 300000,
                "new countdown is ticking down from 5 minutes");
    ASSERT_TRUE(strncmp(lv_label_get_text(ctx.lbl_time), "04:5", 4) == 0, "face shows 04:5x");

    etimer_lifecycle.deinit();
    TEST_EXIT();
}
