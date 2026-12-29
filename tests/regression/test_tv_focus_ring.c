// SPDX-License-Identifier: MIT
/* The TV focus ring must still be there after LVGL is shut down and started
 * again. tv_layout.c is only built into the TV port, so it is included here. */
#include "eapps_test.h"

#include "../../core/ui/src/tv_layout.c"

int main(void) {
    TEST_SUITE("tv focus ring");
    for (int run = 0; run < 3; run++) {
        lv_init();
        lv_display_create(1920, 1080);
        lv_obj_t *card = eapps_tv_card_create(lv_screen_active(), "Title", "Icon", "Text");
        ASSERT_TRUE(lv_obj_get_style_outline_width(card, LV_PART_MAIN) != TV_FOCUS_RING_WIDTH, "no ring without focus");
        lv_obj_add_state(card, LV_STATE_FOCUSED);
        ASSERT_EQ(lv_obj_get_style_outline_width(card, LV_PART_MAIN), TV_FOCUS_RING_WIDTH, "ring width");
        ASSERT_EQ(lv_obj_get_style_outline_pad(card, LV_PART_MAIN), 2, "ring gap");
        ASSERT_EQ(lv_obj_get_style_outline_opa(card, LV_PART_MAIN), LV_OPA_COVER, "ring is opaque");
        ASSERT_EQ(lv_color_to_int(lv_obj_get_style_outline_color(card, LV_PART_MAIN)), TV_FOCUS_COLOR, "ring colour");
        lv_deinit();
    }
    TEST_EXIT();
}
