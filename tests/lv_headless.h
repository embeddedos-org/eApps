// SPDX-License-Identifier: MIT
// Headless LVGL display for native app tests.
// The app tests #include one app's .c file so they can reach its static state;
// this header gives them a display with a test-controlled tick and no output.
#ifndef EAPPS_LV_HEADLESS_H
#define EAPPS_LV_HEADLESS_H

#include "lvgl.h"

#define LVH_W 480
#define LVH_H 320

static uint8_t lvh_fb[LVH_W * LVH_H * 4];
static uint32_t lvh_tick;

static inline void lvh_flush_cb(lv_display_t *d, const lv_area_t *a, uint8_t *px) {
    (void)a; (void)px;
    lv_display_flush_ready(d);
}

static inline uint32_t lvh_tick_cb(void) { return lvh_tick; }

/* Initialise LVGL with a 480x320 display and return its active screen. */
static inline lv_obj_t *lvh_setup(void) {
    lv_init();
    lv_tick_set_cb(lvh_tick_cb);
    lv_display_t *d = lv_display_create(LVH_W, LVH_H);
    lv_display_set_flush_cb(d, lvh_flush_cb);
    lv_display_set_buffers(d, lvh_fb, NULL, sizeof(lvh_fb), LV_DISPLAY_RENDER_MODE_PARTIAL);
    return lv_screen_active();
}

/* Move the LVGL clock forward by `ms`, running timers every 5 ms. */
static inline void lvh_advance(uint32_t ms) {
    for (uint32_t i = 0; i < ms; i += 5) {
        lvh_tick += 5;
        lv_timer_handler();
    }
}

#endif
