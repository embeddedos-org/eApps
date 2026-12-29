// SPDX-License-Identifier: MIT
/* The TV and iOS ports must give LVGL a clock. Without one, lv_tick_get()
 * stays at 0 and no lv_timer ever runs. The display and input drivers are
 * replaced here, so no device or SDK is needed. */
#include "eapps_test.h"

#include "../../port/ios/main_ios.c"
#include "../../port/tv/main_tv.c"

static uint32_t now_ms;
static int fired;

uint32_t eapps_tick_get_ms(void) { return now_ms; }

void lv_port_disp_tv_init(void) { }
void lv_port_disp_tv_deinit(void) { }
void lv_port_indev_tv_init(void) { }
void lv_port_indev_tv_deinit(void) { }
void lv_port_disp_ios_init(void) { }
void lv_port_disp_ios_deinit(void) { }
void lv_port_indev_ios_init(void) { }
void lv_port_indev_ios_deinit(void) { }

static void on_timer(lv_timer_t *t) { (void)t; fired++; }

void eapps_suite_init(void) { lv_timer_create(on_timer, 10, NULL); }

static void check_port(void (*init)(void), uint32_t (*step)(void), void (*deinit)(void)) {
    fired = 0;
    now_ms = 1000;
    init();
    ASSERT_EQ(lv_tick_get(), now_ms, "LVGL reads the platform clock");
    for (int i = 0; i < 50; i++) { now_ms += 10; step(); }
    ASSERT_EQ(lv_tick_get(), 1500, "LVGL time follows the platform clock");
    ASSERT_TRUE(fired >= 49, "a 10 ms timer runs about 50 times in 500 ms");
    deinit();
}

int main(void) {
    TEST_SUITE("port tick source");
    check_port(eapps_tv_init, eapps_tv_step, eapps_tv_deinit);
    check_port(eapps_ios_init, eapps_ios_step, eapps_ios_deinit);
    TEST_EXIT();
}
