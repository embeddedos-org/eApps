// SPDX-License-Identifier: MIT
// Native Snake: the arrow keys and a press on the board steer the snake.
// The app's .c file is included so the test can read its static state; it runs
// on a headless LVGL display with a test-controlled tick and pointer.
#include "eapps_test.h"
#include "../apps/snake/snake.c"

static uint8_t fb[480 * 320 * 2];
static uint32_t tick_ms;
static lv_point_t ptr_pos;
static bool ptr_down;

static void flush_cb(lv_display_t *d, const lv_area_t *a, uint8_t *px) {
    (void)a; (void)px;
    lv_display_flush_ready(d);
}
static uint32_t tick_cb(void) { return tick_ms; }
static void ptr_read_cb(lv_indev_t *indev, lv_indev_data_t *data) {
    (void)indev;
    data->point = ptr_pos;
    data->state = ptr_down ? LV_INDEV_STATE_PRESSED : LV_INDEV_STATE_RELEASED;
}

static void press_key(uint32_t key) {
    lv_obj_send_event(ctx.canvas, LV_EVENT_KEY, &key);
}

/* Press and release the pointer at cell (cx, cy) of the snake's board. */
static void tap_cell(lv_indev_t *ptr, int cx, int cy) {
    lv_area_t a;
    lv_obj_get_coords(ctx.canvas, &a);
    ptr_pos.x = a.x1 + cx * CELL_SZ + CELL_SZ / 2;
    ptr_pos.y = a.y1 + cy * CELL_SZ + CELL_SZ / 2;
    ptr_down = true;  tick_ms += 10; lv_indev_read(ptr);
    ptr_down = false; tick_ms += 10; lv_indev_read(ptr);
}

#define ASSERT_DIR(dx, dy, msg) do { \
    ASSERT_EQ(ctx.dir.x, dx, msg " (dir.x)"); \
    ASSERT_EQ(ctx.dir.y, dy, msg " (dir.y)"); \
} while (0)

int main(void) {
    lv_init();
    lv_tick_set_cb(tick_cb);
    lv_display_t *disp = lv_display_create(480, 320);
    lv_display_set_flush_cb(disp, flush_cb);
    lv_display_set_buffers(disp, fb, NULL, sizeof(fb), LV_DISPLAY_RENDER_MODE_PARTIAL);
    lv_indev_t *ptr = lv_indev_create();
    lv_indev_set_type(ptr, LV_INDEV_TYPE_POINTER);
    lv_indev_set_read_cb(ptr, ptr_read_cb);
    lv_indev_set_mode(ptr, LV_INDEV_MODE_EVENT); /* read only when the test asks */

    TEST_SUITE("Snake - arrow keys");
    ASSERT_TRUE(snake_lifecycle.init(lv_screen_active()), "snake_init returns true");
    ASSERT_DIR(1, 0, "the snake starts moving right");

    press_key(LV_KEY_UP);
    ASSERT_DIR(0, -1, "Up turns the snake up");
    snake_tick(NULL);
    ASSERT_EQ(ctx.body[0].x, 10, "the head moved up (x)");
    ASSERT_EQ(ctx.body[0].y, 6, "the head moved up (y)");

    press_key(LV_KEY_DOWN);
    ASSERT_DIR(0, -1, "Down is refused while moving up: it would reverse onto the neck");

    press_key(LV_KEY_LEFT);
    press_key(LV_KEY_DOWN);
    ASSERT_DIR(-1, 0, "Left then Down before the next move keeps Left (no reversal in one tick)");
    snake_tick(NULL);
    ASSERT_EQ(ctx.body[0].x, 9, "the head moved left (x)");
    ASSERT_EQ(ctx.body[0].y, 6, "the head moved left (y)");

    press_key(LV_KEY_RIGHT);
    ASSERT_DIR(-1, 0, "Right is refused while moving left");
    press_key(LV_KEY_DOWN);
    ASSERT_DIR(0, 1, "Down turns the snake down");

    TEST_SUITE("Snake - press on the board");
    lv_obj_update_layout(lv_screen_active());
    snake_tick(NULL); /* moving down: head (9,6) -> (9,7) */
    tap_cell(ptr, 15, 7);
    ASSERT_DIR(1, 0, "a press right of the head turns the snake right");
    snake_tick(NULL); /* head (10,7) */
    tap_cell(ptr, 10, 2);
    ASSERT_DIR(0, -1, "a press above the head turns the snake up");
    snake_tick(NULL); /* head (10,6) */
    ASSERT_EQ(ctx.body[0].y, 6, "the head moved up after the press");
    tap_cell(ptr, 10, 12);
    ASSERT_DIR(0, -1, "a press straight below the head does not reverse the snake");
    tap_cell(ptr, 3, 12);
    ASSERT_DIR(-1, 0, "a press down and to the left turns the snake left");

    snake_lifecycle.deinit();
    TEST_EXIT();
}
