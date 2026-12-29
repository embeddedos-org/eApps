// SPDX-License-Identifier: MIT
// eRemote opened on a NULL scaffold and crashed: every function in widgets.c
// returned NULL. Uses the real widgets.
#include "eapps_test.h"
#include "headless_lvgl.h"
#include "eapps/widgets.h"
#include "../../apps/eremote/eremote.c"
#include "../../apps/eremote/eremote_engine.c"

int main(void) {
    lv_obj_t *scr = hl_start();

    TEST_SUITE("Scaffold and card");
    lv_obj_t *root = eapps_scaffold_create(scr, "Title", false);
    ASSERT_NOT_NULL(root, "scaffold is created");
    if (!root) TEST_EXIT();
    ASSERT_EQ(lv_obj_get_child_count(root), 2, "scaffold has a header and a body");
    lv_obj_t *header = lv_obj_get_child(root, 0);
    lv_obj_t *body = lv_obj_get_child(root, 1);
    ASSERT_STR_EQ(lv_label_get_text(lv_obj_get_child(header, 0)), "Title", "header shows the title");
    lv_obj_update_layout(root);
    ASSERT_EQ(lv_obj_get_width(root), 480, "scaffold is as wide as the screen");
    ASSERT_EQ(lv_obj_get_height(root), 320, "scaffold is as high as the screen");
    ASSERT_EQ(lv_obj_get_y(body), lv_obj_get_height(header), "body starts below the header");
    ASSERT_EQ(lv_obj_get_height(body), 320 - lv_obj_get_height(header), "body fills the rest");

    lv_obj_t *card = eapps_card_create(body);
    ASSERT_NOT_NULL(card, "card is created");
    ASSERT_TRUE(card && lv_obj_get_parent(card) == body, "card is a child of its parent");
    lv_obj_t *untitled = eapps_scaffold_create(scr, NULL, false);
    ASSERT_NOT_NULL(untitled, "a NULL title is accepted");
    lv_obj_clean(scr);

    TEST_SUITE("eRemote opens");
    ASSERT_TRUE(eremote_lifecycle.init(scr), "eRemote init returns true");
    for (int i = 0; i < s_device_count; i++) {
        lv_obj_send_event(lv_obj_get_child(s_device_row, i), LV_EVENT_CLICKED, NULL);
        ASSERT_EQ(s_active_idx, i, "the tapped device is active");
        lv_refr_now(NULL);
    }
    ASSERT_NOT_NULL(s_temp_lbl, "the AC panel shows its temperature");
    TEST_EXIT();
}
