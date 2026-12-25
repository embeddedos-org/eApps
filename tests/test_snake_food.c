// SPDX-License-Identifier: MIT
// Native Snake: after the snake eats, the next food goes on a cell the snake
// does not cover, and over many meals it turns up all over the board.
// The app's .c file is included so the test can set and read its static state;
// it runs on a headless LVGL display.
#include "eapps_test.h"
#include "../apps/snake/snake.c"

static uint8_t fb[480 * 320 * 2];

static void flush_cb(lv_display_t *d, const lv_area_t *a, uint8_t *px) {
    (void)a; (void)px;
    lv_display_flush_ready(d);
}

static bool on_snake(pt_t p) {
    for (int i = 0; i < ctx.len; i++)
        if (ctx.body[i].x == p.x && ctx.body[i].y == p.y) return true;
    return false;
}

int main(void) {
    lv_init();
    lv_display_t *disp = lv_display_create(480, 320);
    lv_display_set_flush_cb(disp, flush_cb);
    lv_display_set_buffers(disp, fb, NULL, sizeof(fb), LV_DISPLAY_RENDER_MODE_PARTIAL);
    ASSERT_TRUE(snake_lifecycle.init(lv_screen_active()), "snake_init returns true");

    TEST_SUITE("Snake - food never lands on the snake");
    /* A straight snake on row 7, head (14,7) to tail (7,7), about to eat the
     * food at (15,7). The tail must stay on the board after the meal. */
    ctx.len = 8;
    for (int i = 0; i < ctx.len; i++) ctx.body[i] = (pt_t){14 - i, 7};
    ctx.dir = (pt_t){1, 0};
    ctx.food = (pt_t){15, 7};
    ctx.running = true;
    snake_tick(NULL);
    ASSERT_TRUE(ctx.running, "the snake is still alive after eating");
    ASSERT_EQ(ctx.body[0].x, 15, "the snake ate the food");
    ASSERT_TRUE(!on_snake(ctx.food), "the new food is not under the snake");
    if (on_snake(ctx.food))
        fprintf(stderr, "  food placed at (%d,%d), which the snake covers\n", ctx.food.x, ctx.food.y);

    TEST_SUITE("Snake - food turns up all over the board");
    static bool seen[GRID_H][GRID_W];
    bool row_seen[GRID_H] = { false };
    int cells = 0, rows = 0, under = 0;
    for (int meal = 0; meal < 200; meal++) {
        /* a one-cell snake right next to the food, heading into it */
        pt_t f = ctx.food;
        ctx.len = 1;
        ctx.dir = (pt_t){f.x > 0 ? 1 : -1, 0};
        ctx.body[0] = (pt_t){f.x - ctx.dir.x, f.y};
        ctx.running = true;
        snake_tick(NULL);
        if (on_snake(ctx.food)) under++;
        if (!seen[ctx.food.y][ctx.food.x]) { seen[ctx.food.y][ctx.food.x] = true; cells++; }
        if (!row_seen[ctx.food.y]) { row_seen[ctx.food.y] = true; rows++; }
    }
    printf("  200 meals: food on %d distinct cells in %d of %d rows\n", cells, rows, GRID_H);
    ASSERT_EQ(under, 0, "no food lands under the snake");
    ASSERT_EQ(rows, GRID_H, "food turns up in every row");
    ASSERT_TRUE(cells >= 100, "food turns up on at least 100 different cells in 200 meals");

    snake_lifecycle.deinit();
    TEST_EXIT();
}
