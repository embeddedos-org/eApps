// SPDX-License-Identifier: MIT
// Minesweeper (native): a click reveals a cell, a long press flags it (#194).
// The events are sent straight to the cell buttons, and nothing runs LVGL's
// layout or refresh, so the test does not depend on how the grid is laid out.
#include "eapps_test.h"
#include "lvgl_headless.h"
#include "minesweeper.c"

#define MINE(r, c)     (ctx.board[r][c] & 1)
#define REVEALED(r, c) ((ctx.board[r][c] & 2) != 0)
#define FLAGGED(r, c)  ((ctx.board[r][c] & 4) != 0)

static lv_obj_t *g_screen;

static void start_game(void) {
    lv_obj_clean(g_screen);
    ASSERT_TRUE(minesweeper_lifecycle.init(g_screen), "minesweeper init");
}

static void click(int r, int c) { lv_obj_send_event(ctx.btns[r][c], LV_EVENT_SHORT_CLICKED, NULL); }
static void long_press(int r, int c) { lv_obj_send_event(ctx.btns[r][c], LV_EVENT_LONG_PRESSED, NULL); }

static int adjacent(int r, int c) {
    int n = 0;
    for (int dr = -1; dr <= 1; dr++) for (int dc = -1; dc <= 1; dc++) {
        int rr = r + dr, cc = c + dc;
        if (rr >= 0 && rr < MS_H && cc >= 0 && cc < MS_W && MINE(rr, cc)) n++;
    }
    return n;
}

static int count_revealed(void) {
    int n = 0;
    for (int r = 0; r < MS_H; r++) for (int c = 0; c < MS_W; c++) n += REVEALED(r, c);
    return n;
}

/* First cell, in row order, that is safe and has `want_zero` ? no : some mines around it. */
static bool find_safe(bool want_zero, int *out_r, int *out_c) {
    for (int r = 0; r < MS_H; r++) for (int c = 0; c < MS_W; c++)
        if (!MINE(r, c) && (adjacent(r, c) == 0) == want_zero) { *out_r = r; *out_c = c; return true; }
    return false;
}

static void test_flag(void) {
    TEST_SUITE("long press toggles a flag");
    start_game();
    long_press(0, 0);
    ASSERT_TRUE(FLAGGED(0, 0), "long press flags the cell");
    ASSERT_EQ(ctx.flags, 1, "flag count after flagging");
    ASSERT_STR_EQ(lv_label_get_text(ctx.lbl_status), "Flags: 1 / 10", "status shows the flag count");
    click(0, 0);
    ASSERT_FALSE(REVEALED(0, 0), "a flagged cell is not revealed by a click");
    long_press(0, 0);
    ASSERT_FALSE(FLAGGED(0, 0), "second long press removes the flag");
    ASSERT_EQ(ctx.flags, 0, "flag count after unflagging");
}

static void test_reveal_number(void) {
    TEST_SUITE("click reveals a numbered cell");
    start_game();
    int r, c;
    ASSERT_TRUE(find_safe(false, &r, &c), "board has a safe cell next to a mine");
    click(r, c);
    ASSERT_TRUE(REVEALED(r, c), "clicked cell is revealed");
    ASSERT_EQ(ctx.revealed, 1, "only that cell is revealed");
    ASSERT_EQ(count_revealed(), 1, "board agrees with the counter");
    ASSERT_FALSE(ctx.game_over, "game goes on");
    click(r, c);
    ASSERT_EQ(ctx.revealed, 1, "clicking a revealed cell changes nothing");
}

static void test_reveal_empty_area(void) {
    TEST_SUITE("click on an empty cell opens the area around it");
    start_game();
    int r, c;
    ASSERT_TRUE(find_safe(true, &r, &c), "board has a cell with no mines around it");
    click(r, c);
    ASSERT_GT(ctx.revealed, 1, "more than one cell revealed");
    ASSERT_EQ(count_revealed(), ctx.revealed, "board agrees with the counter");
    for (int rr = 0; rr < MS_H; rr++) for (int cc = 0; cc < MS_W; cc++) {
        if (!REVEALED(rr, cc)) continue;
        ASSERT_FALSE(MINE(rr, cc), "no mine is revealed");
        if (adjacent(rr, cc) != 0) continue;
        for (int dr = -1; dr <= 1; dr++) for (int dc = -1; dc <= 1; dc++) {
            int nr = rr + dr, nc = cc + dc;
            if (nr >= 0 && nr < MS_H && nc >= 0 && nc < MS_W)
                ASSERT_TRUE(REVEALED(nr, nc), "every neighbour of an empty cell is revealed");
        }
    }
}

static void test_mine_ends_game(void) {
    TEST_SUITE("click on a mine ends the game");
    start_game();
    int mr = -1, mc = -1, sr, sc;
    for (int r = 0; r < MS_H && mr < 0; r++) for (int c = 0; c < MS_W; c++)
        if (MINE(r, c)) { mr = r; mc = c; break; }
    ASSERT_TRUE(mr >= 0, "board has a mine");
    ASSERT_TRUE(find_safe(false, &sr, &sc), "board has a safe cell");
    click(mr, mc);
    ASSERT_TRUE(ctx.game_over, "game is over");
    ASSERT_STR_EQ(lv_label_get_text(ctx.lbl_status), "Boom! Game over", "status says so");
    click(sr, sc);
    long_press(sr, sc);
    ASSERT_EQ(ctx.revealed, 0, "no reveal after game over");
    ASSERT_EQ(ctx.flags, 0, "no flag after game over");
}

static void test_grid_click_ignored(void) {
    TEST_SUITE("a click on the grid outside the cells changes nothing");
    start_game();
    lv_obj_t *grid = lv_obj_get_parent(ctx.btns[0][0]);
    lv_obj_send_event(grid, LV_EVENT_SHORT_CLICKED, NULL);
    lv_obj_send_event(grid, LV_EVENT_LONG_PRESSED, NULL);
    ASSERT_EQ(ctx.revealed, 0, "nothing revealed");
    ASSERT_EQ(ctx.flags, 0, "nothing flagged");
    ASSERT_FALSE(ctx.game_over, "game goes on");
}

static void test_win(void) {
    TEST_SUITE("revealing every safe cell wins");
    start_game();
    for (int r = 0; r < MS_H; r++) for (int c = 0; c < MS_W; c++)
        if (!MINE(r, c)) click(r, c);
    ASSERT_EQ(ctx.revealed, MS_W * MS_H - MS_MINES, "every safe cell revealed");
    ASSERT_TRUE(ctx.game_over, "game is over");
    ASSERT_STR_EQ(lv_label_get_text(ctx.lbl_status), "You win!", "status says so");
}

int main(void) {
    g_screen = headless_setup();
    test_flag();
    test_reveal_number();
    test_reveal_empty_area();
    test_mine_ends_game();
    test_grid_click_ignored();
    test_win();
    minesweeper_lifecycle.deinit();
    TEST_EXIT();
}
