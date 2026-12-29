// SPDX-License-Identifier: MIT
// eRemote: play and pause must be remembered for each device.
#include "eapps_test.h"
#include "headless_lvgl.h"
#include "stand_in_widgets.h"
// The sources are included to reach the app's state and to build this test in
// every category configuration.
#include "../../apps/eremote/eremote.c"
#include "../../apps/eremote/eremote_engine.c"

static void press_play(int device) {
    s_active_idx = device;
    media_play_cb(NULL);
}

int main(void) {
    lv_obj_t *scr = hl_start();
    TEST_SUITE("eRemote play state");
    eremote_lifecycle.init(scr);
    press_play(2);
    ASSERT_STR_EQ(lv_label_get_text(s_status_lbl), "Play", "Apple TV, first press");
    press_play(0);
    ASSERT_STR_EQ(lv_label_get_text(s_status_lbl), "Play", "Sony TV, first press");
    press_play(2);
    ASSERT_STR_EQ(lv_label_get_text(s_status_lbl), "Pause", "Apple TV, second press");
    press_play(0);
    ASSERT_STR_EQ(lv_label_get_text(s_status_lbl), "Pause", "Sony TV, second press");
    TEST_EXIT();
}
