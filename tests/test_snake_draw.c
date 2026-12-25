// SPDX-License-Identifier: MIT
// Native Snake: the board canvas shows the snake and the food.
// The app's .c file is included so the test can read its static state; it runs
// on a headless LVGL display and reads the canvas pixels back.
#include "eapps_test.h"
#include "../apps/snake/snake.c"

static uint8_t fb[480 * 320 * 2];

static void flush_cb(lv_display_t *d, const lv_area_t *a, uint8_t *px) {
    (void)a; (void)px;
    lv_display_flush_ready(d);
}

/* 'S' snake (green), 'F' food (red), 'B' background (dark), '?' anything else.
 * The pixel is read from the canvas buffer directly: lv_canvas_get_px() in
 * LVGL 9.2 reads the wrong pixel for RGB565 (it adds the x offset twice). */
static char cell_kind(int cx, int cy) {
    lv_draw_buf_t *buf = lv_canvas_get_draw_buf(ctx.canvas);
    if (buf == NULL || buf->header.cf != LV_COLOR_FORMAT_RGB565) return '?';
    uint16_t px = *(const uint16_t *)lv_draw_buf_goto_xy(buf, (uint32_t)(cx * CELL_SZ + CELL_SZ / 2),
                                                         (uint32_t)(cy * CELL_SZ + CELL_SZ / 2));
    int r = (px >> 11) << 3, g = ((px >> 5) & 0x3F) << 2, b = (px & 0x1F) << 3;
    if (g > 0x80 && r < 0x80) return 'S';
    if (r > 0x80 && g < 0x80) return 'F';
    if (r < 0x40 && g < 0x40 && b < 0x40) return 'B';
    return '?';
}

int main(void) {
    lv_init();
    lv_display_t *disp = lv_display_create(480, 320);
    lv_display_set_flush_cb(disp, flush_cb);
    lv_display_set_buffers(disp, fb, NULL, sizeof(fb), LV_DISPLAY_RENDER_MODE_PARTIAL);

    TEST_SUITE("Snake - the board is drawn");
    ASSERT_TRUE(snake_lifecycle.init(lv_screen_active()), "snake_init returns true");
    ASSERT_TRUE(lv_canvas_get_draw_buf(ctx.canvas) != NULL, "the board canvas has a pixel buffer");
    ASSERT_EQ(cell_kind(10, 7), 'S', "the head cell (10,7) shows the snake");
    ASSERT_EQ(cell_kind(8, 7), 'S', "the tail cell (8,7) shows the snake");
    ASSERT_EQ(cell_kind(15, 7), 'F', "the food cell (15,7) shows the food");
    ASSERT_EQ(cell_kind(3, 3), 'B', "an empty cell shows the background");

    snake_tick(NULL);
    ASSERT_EQ(cell_kind(11, 7), 'S', "after a move the new head cell (11,7) shows the snake");
    ASSERT_EQ(cell_kind(8, 7), 'B', "after a move the cell the tail left (8,7) is cleared");

    /* the canvas is a full-size board on the screen */
    lv_obj_update_layout(lv_screen_active());
    ASSERT_EQ(lv_obj_get_width(ctx.canvas), GRID_W * CELL_SZ, "canvas width is the board width");
    ASSERT_EQ(lv_obj_get_height(ctx.canvas), GRID_H * CELL_SZ, "canvas height is the board height");
    lv_refr_now(NULL);

    snake_lifecycle.deinit();
    TEST_EXIT();
}
