// SPDX-License-Identifier: MIT
// TV port remote-control input (port/tv/lv_port_indev_tv.c), driven through a
// real LVGL keypad indev. No pixels are drawn: the display only gives the
// focused object a screen to live on.
#include "lvgl.h"
#include "eapps_test.h"
#include <stdbool.h>
#include <stdint.h>

void eapps_tv_process_key(uint32_t key, bool pressed);
void lv_port_indev_tv_init(void);
void lv_port_indev_tv_deinit(void);

static int      s_key_events = 0;
static uint32_t s_last_key   = 0;

static void key_cb(lv_event_t *e)
{
    s_key_events++;
    s_last_key = lv_event_get_key(e);
}

static lv_indev_t *s_indev;

/* One remote button press and release, each seen by one LVGL read. */
static void press_release(uint32_t key)
{
    eapps_tv_process_key(key, true);
    lv_indev_read(s_indev);
    eapps_tv_process_key(key, false);
    lv_indev_read(s_indev);
}

static void test_unmapped_key_is_ignored(void)
{
    TEST_SUITE("TV remote: unmapped keys");

    s_key_events = 0;
    press_release(0x05); /* Enter/OK */
    ASSERT_EQ(s_key_events, 1, "OK button sends one key");
    ASSERT_EQ(s_last_key, LV_KEY_ENTER, "OK button is LV_KEY_ENTER");

    /* 0x07 is not in the key map (a volume or menu button, say) */
    press_release(0x07);
    ASSERT_EQ(s_key_events, 1, "an unmapped button sends no key");

    press_release(0xFF);
    ASSERT_EQ(s_key_events, 1, "another unmapped button sends no key");

    press_release(0x02); /* Down */
    ASSERT_EQ(s_key_events, 2, "a mapped button still works after an unmapped one");
    ASSERT_EQ(s_last_key, LV_KEY_DOWN, "Down button is LV_KEY_DOWN");
}

int main(void)
{
    lv_init();
    lv_display_t *disp = lv_display_create(1920, 1080);
    if (!disp) { fprintf(stderr, "FAIL: lv_display_create\n"); return 1; }

    lv_obj_t *obj = lv_obj_create(lv_screen_active());
    lv_obj_add_event_cb(obj, key_cb, LV_EVENT_KEY, NULL);
    lv_group_t *group = lv_group_create();
    lv_group_add_obj(group, obj);

    lv_port_indev_tv_init();
    s_indev = lv_indev_get_next(NULL);
    if (!s_indev) { fprintf(stderr, "FAIL: no indev created\n"); return 1; }
    lv_indev_set_group(s_indev, group);

    test_unmapped_key_is_ignored();

    lv_port_indev_tv_deinit();
    TEST_EXIT();
}
