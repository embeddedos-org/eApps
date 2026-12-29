// SPDX-License-Identifier: MIT
// eRemote: a device added with the + card must get its own card at once.
#include "eapps_test.h"
#include "headless_lvgl.h"
#include "stand_in_widgets.h"
// The sources are included to reach the app's state and to build this test in
// every category configuration.
#include "../../apps/eremote/eremote.c"
#include "../../apps/eremote/eremote_engine.c"

static void press_add(void) {
    lv_obj_send_event(lv_obj_get_child(s_device_row, -1), LV_EVENT_CLICKED, NULL);
}

int main(void) {
    lv_obj_t *scr = hl_start();
    TEST_SUITE("eRemote add device");
    eremote_lifecycle.init(scr);
    ASSERT_EQ(lv_obj_get_child_count(s_device_row), 5, "four devices and the + card");
    press_add();
    ASSERT_EQ(s_device_count, 5, "the device is stored");
    ASSERT_EQ(lv_obj_get_child_count(s_device_row), 6, "the new device has a card");
    ASSERT_STR_EQ(lv_label_get_text(s_status_lbl), "Device added", "the status line says so");
    lv_obj_t *card = lv_obj_get_child(s_device_row, 4);
    ASSERT_STR_EQ(lv_label_get_text(lv_obj_get_child(card, 0)), "New Device", "the card shows its name");
    lv_obj_send_event(card, LV_EVENT_CLICKED, NULL);
    ASSERT_EQ(s_active_idx, 4, "the new device can be chosen");
    for (int i = 0; i < MAX_DEVICES; i++) press_add();
    ASSERT_EQ(s_device_count, MAX_DEVICES, "adding stops at the limit");
    ASSERT_EQ(lv_obj_get_child_count(s_device_row), MAX_DEVICES + 1, "one card for each device");
    TEST_EXIT();
}
