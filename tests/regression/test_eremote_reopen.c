// SPDX-License-Identifier: MIT
// eRemote: closing the app must forget its objects, or the next open deletes
// them a second time.
#include "eapps_test.h"
#include "headless_lvgl.h"
#include "stand_in_widgets.h"
// The sources are included to reach the app's state and to build this test in
// every category configuration.
#include "../../apps/eremote/eremote.c"
#include "../../apps/eremote/eremote_engine.c"

int main(void) {
    lv_obj_t *scr = hl_start();
    TEST_SUITE("eRemote reopen");
    eremote_lifecycle.init(scr);
    eremote_lifecycle.deinit();
    ASSERT_TRUE(!s_root && !s_device_row && !s_remote_panel && !s_status_lbl && !s_vol_lbl &&
                !s_ch_lbl && !s_power_btn && !s_temp_lbl && !s_nav_bar,
                "deinit forgets every object");
    /* A leftover pointer makes the second init hang in an LVGL assert. */
    if (t_failures) TEST_EXIT();
    lv_obj_clean(scr);
    ASSERT_TRUE(eremote_lifecycle.init(scr), "the app opens again");
    ASSERT_EQ(lv_obj_get_child_count(s_device_row), 5, "the device cards are back");
    TEST_EXIT();
}
