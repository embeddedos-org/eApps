// SPDX-License-Identifier: MIT
// Off-screen LVGL display for regression tests: no window, manual clock.
#ifndef REGRESSION_HEADLESS_LVGL_H
#define REGRESSION_HEADLESS_LVGL_H

#include "lvgl.h"

static uint8_t hl_buf[480 * 40 * 4];
static uint32_t hl_ms;

static void hl_flush(lv_display_t *d, const lv_area_t *a, uint8_t *px) {
    (void)a; (void)px;
    lv_display_flush_ready(d);
}
static uint32_t hl_tick(void) { return hl_ms; }

/* Start LVGL and return the active screen (480x320). */
static lv_obj_t *hl_start(void) {
    lv_init();
    lv_tick_set_cb(hl_tick);
    lv_display_t *d = lv_display_create(480, 320);
    lv_display_set_flush_cb(d, hl_flush);
    lv_display_set_buffers(d, hl_buf, NULL, sizeof(hl_buf), LV_DISPLAY_RENDER_MODE_PARTIAL);
    return lv_screen_active();
}

#endif
