// SPDX-License-Identifier: MIT
// Minesweeper (native): the mines are placed from a clock seed, so two games
// started at different times do not get the same board.
#include "eapps_test.h"
#include "lv_headless.h"
#include "minesweeper.c"

static int count_mines(void) {
    int n = 0;
    for (int r = 0; r < MS_H; r++)
        for (int c = 0; c < MS_W; c++) n += ctx.board[r][c] & 1;
    return n;
}

int main(void) {
    lv_obj_t *scr = lvh_setup();
    TEST_SUITE("minesweeper seed");

    uint8_t first[MS_H][MS_W];
    lvh_tick = 1000; /* LVGL's clock at launch */
    ASSERT_TRUE(minesweeper_lifecycle.init(scr), "first init succeeds");
    ASSERT_EQ(count_mines(), MS_MINES, "first board has every mine");
    memcpy(first, ctx.board, sizeof(first));

    /* No layout pass is run: this test is only about where the mines go. */
    lv_obj_clean(scr);
    lvh_tick = 2000;
    ASSERT_TRUE(minesweeper_lifecycle.init(scr), "second init succeeds");
    ASSERT_EQ(count_mines(), MS_MINES, "second board has every mine");
    ASSERT_TRUE(memcmp(first, ctx.board, sizeof(first)) != 0,
                "games started at different times get different boards");

    minesweeper_lifecycle.deinit();
    TEST_EXIT();
}
