// SPDX-License-Identifier: MIT
// Snake (native): the snake keeps its length until it eats, then grows by one.
#include "eapps_test.h"
#include "lv_headless.h"
#include "snake.c"

static int adjacent(pt_t a, pt_t b) {
    return abs(a.x - b.x) + abs(a.y - b.y) == 1;
}

static int body_is_connected(void) {
    for (int i = 1; i < ctx.len; i++)
        if (!adjacent(ctx.body[i - 1], ctx.body[i])) return 0;
    return 1;
}

int main(void) {
    lv_obj_t *scr = lvh_setup();
    TEST_SUITE("snake length");

    ASSERT_TRUE(snake_lifecycle.init(scr), "init succeeds");
    ASSERT_EQ(ctx.len, 3, "starts with 3 segments");

    /* Head (10,7) moves right; the food is at (15,7), five ticks away. */
    for (int t = 1; t <= 4; t++) {
        snake_tick(NULL);
        ASSERT_EQ(ctx.len, 3, "length unchanged while not eating");
    }
    ASSERT_EQ(ctx.body[0].x, 14, "head advanced one cell per tick");
    ASSERT_EQ(ctx.body[2].x, 12, "tail follows the head");
    ASSERT_TRUE(body_is_connected(), "body is connected before eating");

    snake_tick(NULL); /* eats the food at (15,7) */
    ASSERT_EQ(ctx.score, 10, "food eaten");
    ASSERT_EQ(ctx.len, 4, "eating grows the snake by one");
    ASSERT_EQ(ctx.body[0].x, 15, "head on the food cell");
    ASSERT_EQ(ctx.body[3].x, 12, "tail stays put on the tick it grows");
    ASSERT_TRUE(body_is_connected(), "body is connected after eating");

    snake_tick(NULL);
    ASSERT_EQ(ctx.len, 4, "length kept after growing");
    ASSERT_TRUE(ctx.running, "still running");
    ASSERT_TRUE(body_is_connected(), "body is connected after moving on");

    snake_lifecycle.deinit();
    TEST_EXIT();
}
