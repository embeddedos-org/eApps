// SPDX-License-Identifier: MIT
// Headless LVGL display for app tests: no window, no input device, a
// manual tick. Tests #include an app's .c after this header so they can
// drive its callbacks and read its state.
#ifndef EAPPS_LVGL_HEADLESS_H
#define EAPPS_LVGL_HEADLESS_H

#include <stdint.h>
#include "lvgl.h"

#define HEADLESS_W 480
#define HEADLESS_H 320

static uint8_t headless_fb[HEADLESS_W * HEADLESS_H * 4];
static uint32_t headless_tick;

static inline void headless_flush(lv_display_t *d, const lv_area_t *a, uint8_t *px) {
    (void)a; (void)px;
    lv_display_flush_ready(d);
}
static inline uint32_t headless_tick_cb(void) { return headless_tick; }

/* Initialise LVGL with an off-screen display and return its active screen. */
static inline lv_obj_t *headless_setup(void) {
    lv_init();
    lv_tick_set_cb(headless_tick_cb);
    lv_display_t *d = lv_display_create(HEADLESS_W, HEADLESS_H);
    lv_display_set_flush_cb(d, headless_flush);
    lv_display_set_buffers(d, headless_fb, NULL, sizeof(headless_fb),
                           LV_DISPLAY_RENDER_MODE_PARTIAL);
    return lv_screen_active();
}

/* Advance the LVGL clock by ms, running due timers every 5 ms. */
static inline void headless_advance(uint32_t ms) {
    for (uint32_t i = 0; i < ms; i += 5) {
        headless_tick += 5;
        lv_timer_handler();
    }
}

#endif /* EAPPS_LVGL_HEADLESS_H */
