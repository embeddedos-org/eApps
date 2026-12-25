// SPDX-License-Identifier: MIT
// TV layout helpers (core/ui/src/tv_layout.c) on a real LVGL object tree.
// No pixels are drawn: the display only provides a screen.
#include "lvgl.h"
#include "eapps/tv_layout.h"
#include "eapps_test.h"

static void test_overscan_on_new_object(void)
{
    TEST_SUITE("TV overscan: object sized just before the call");

    /* the usual order: create a container, size it, apply overscan */
    lv_obj_t *panel = lv_obj_create(lv_screen_active());
    lv_obj_set_size(panel, 1000, 600);
    eapps_tv_apply_overscan(panel);

    ASSERT_EQ(lv_obj_get_style_pad_left(panel, LV_PART_MAIN), 1000 * TV_OVERSCAN_PCT / 100, "left pad is 5% of width");
    ASSERT_EQ(lv_obj_get_style_pad_right(panel, LV_PART_MAIN), 1000 * TV_OVERSCAN_PCT / 100, "right pad is 5% of width");
    ASSERT_EQ(lv_obj_get_style_pad_top(panel, LV_PART_MAIN), 600 * TV_OVERSCAN_PCT / 100, "top pad is 5% of height");
    ASSERT_EQ(lv_obj_get_style_pad_bottom(panel, LV_PART_MAIN), 600 * TV_OVERSCAN_PCT / 100, "bottom pad is 5% of height");
}

static void test_overscan_on_screen(void)
{
    TEST_SUITE("TV overscan: screen");

    lv_obj_t *scr = lv_screen_active();
    eapps_tv_apply_overscan(scr);
    ASSERT_EQ(lv_obj_get_style_pad_left(scr, LV_PART_MAIN), 1920 * TV_OVERSCAN_PCT / 100, "screen left pad");
    ASSERT_EQ(lv_obj_get_style_pad_top(scr, LV_PART_MAIN), 1080 * TV_OVERSCAN_PCT / 100, "screen top pad");
}

int main(void)
{
    lv_init();
    if (!lv_display_create(1920, 1080)) { fprintf(stderr, "FAIL: lv_display_create\n"); return 1; }

    test_overscan_on_new_object();
    test_overscan_on_screen();

    TEST_EXIT();
}
