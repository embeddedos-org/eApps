// SPDX-License-Identifier: MIT
// Native Snake: the head may move into the cell the tail is leaving on the
// same move; it still dies on the rest of its body. The app's .c file
// is included so the test can set and read its static state; it runs on a
// headless LVGL display.
#include "eapps_test.h"
#include "../apps/snake/snake.c"

static uint8_t fb[480 * 320 * 2];

static void flush_cb(lv_display_t *d, const lv_area_t *a, uint8_t *px) {
    (void)a; (void)px;
    lv_display_flush_ready(d);
}

/* A 4-cell snake coiled in a 2x2 square: head (5,5), then (6,5), (6,6),
 * tail (5,6), heading down into the tail's cell. */
static void coil(void) {
    ctx.len = 4;
    ctx.body[0] = (pt_t){5, 5};
    ctx.body[1] = (pt_t){6, 5};
    ctx.body[2] = (pt_t){6, 6};
    ctx.body[3] = (pt_t){5, 6};
    ctx.dir = (pt_t){0, 1};
    ctx.running = true;
}

int main(void) {
    lv_init();
    lv_display_t *disp = lv_display_create(480, 320);
    lv_display_set_flush_cb(disp, flush_cb);
    lv_display_set_buffers(disp, fb, NULL, sizeof(fb), LV_DISPLAY_RENDER_MODE_PARTIAL);
    ASSERT_TRUE(snake_lifecycle.init(lv_screen_active()), "snake_init returns true");

    TEST_SUITE("Snake - moving into the cell the tail leaves");
    coil();
    ctx.food = (pt_t){15, 7};
    snake_tick(NULL);
    ASSERT_TRUE(ctx.running, "the snake survives moving into the cell its tail leaves");
    ASSERT_EQ(ctx.body[0].x, 5, "the head moved into the old tail cell (x)");
    ASSERT_EQ(ctx.body[0].y, 6, "the head moved into the old tail cell (y)");

    TEST_SUITE("Snake - other body cells still end the game");
    coil();
    ctx.dir = (pt_t){1, 0}; /* right, into (6,5), the neck */
    snake_tick(NULL);
    ASSERT_FALSE(ctx.running, "moving into the neck ends the game");


    snake_lifecycle.deinit();
    TEST_EXIT();
}
