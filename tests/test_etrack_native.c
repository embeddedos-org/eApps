// SPDX-License-Identifier: MIT
// eTrack (native): a tap anywhere on a package card opens its details (#199).
#include "eapps_test.h"
#include "lvgl_headless.h"
#include "etrack.c"

/* A pointer input device that reports a press at g_point while g_pressed. */
static lv_point_t g_point;
static bool g_pressed;
static void pointer_read(lv_indev_t *indev, lv_indev_data_t *data) {
    (void)indev;
    data->point = g_point;
    data->state = g_pressed ? LV_INDEV_STATE_PRESSED : LV_INDEV_STATE_RELEASED;
}

static lv_point_t centre_of(lv_obj_t *obj) {
    lv_area_t a;
    lv_obj_get_coords(obj, &a);
    lv_point_t p = { (a.x1 + a.x2) / 2, (a.y1 + a.y2) / 2 };
    return p;
}

static void tap(lv_point_t p) {
    g_point = p;
    g_pressed = true;
    headless_advance(100);
    g_pressed = false;
    headless_advance(100);
}

/* show_detail() starts its view with a "Back" button; the list view starts
 * with a plain header container. */
static bool showing_detail(void) {
    lv_obj_t *first = lv_obj_get_child(s_vw, 0);
    return first && lv_obj_check_type(first, &lv_button_class);
}

/* Builds the list and taps the given part of the first package card. */
static void tap_card_part(const char *what, int row_child, int label_child) {
    show_list();
    lv_obj_update_layout(s_root);
    ASSERT_FALSE(showing_detail(), "list view is shown before the tap");
    lv_obj_t *card = lv_obj_get_child(s_vw, 1); /* child 0 is the header */
    lv_obj_t *target = lv_obj_get_child(card, row_child);
    if (label_child >= 0) target = lv_obj_get_child(target, label_child);
    ASSERT_NOT_NULL_RETURN(target, what);
    tap(centre_of(target));
    ASSERT_TRUE(showing_detail(), what);
}

int main(void) {
    TEST_SUITE("eTrack native card taps");
    lv_obj_t *scr = headless_setup();
    lv_indev_t *indev = lv_indev_create();
    lv_indev_set_type(indev, LV_INDEV_TYPE_POINTER);
    lv_indev_set_read_cb(indev, pointer_read);
    ASSERT_TRUE(etrack_lifecycle.init(scr), "etrack init");

    tap_card_part("tap on the package name opens details", 0, 0);
    tap_card_part("tap on the status text opens details", 0, 1);
    tap_card_part("tap on the tracking number opens details", 1, -1);

    etrack_lifecycle.deinit();
    TEST_EXIT();
}
