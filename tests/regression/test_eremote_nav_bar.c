// SPDX-License-Identifier: MIT
// eRemote: the navigation bar must stay last when another device is chosen.
#include "eapps_test.h"
#include "headless_lvgl.h"
#include "stand_in_widgets.h"
// The sources are included to reach the app's state and to build this test in
// every category configuration.
#include "../../apps/eremote/eremote.c"
#include "../../apps/eremote/eremote_engine.c"

static void check_order(const char *when) {
    char msg[96];
    int nav = lv_obj_get_index(s_nav_bar);
    snprintf(msg, sizeof(msg), "%s: status, devices, panel, navigation", when);
    ASSERT_TRUE(lv_obj_get_index(s_status_lbl) == 0 && lv_obj_get_index(s_device_row) == 1 &&
                lv_obj_get_index(s_remote_panel) == 2 && nav == 3, msg);
    lv_obj_update_layout(s_root);
    snprintf(msg, sizeof(msg), "%s: navigation is below the panel", when);
    ASSERT_GT(lv_obj_get_y(s_nav_bar), lv_obj_get_y(s_remote_panel), msg);
}

int main(void) {
    lv_obj_t *scr = hl_start();
    TEST_SUITE("eRemote navigation bar");
    eremote_lifecycle.init(scr);
    check_order("after opening");
    for (int i = 0; i < 4; i++) {
        lv_obj_send_event(lv_obj_get_child(s_device_row, i), LV_EVENT_CLICKED, NULL);
        check_order(s_devices[i].name);
    }
    TEST_EXIT();
}
