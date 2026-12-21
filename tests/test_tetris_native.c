// SPDX-License-Identifier: MIT
// Tetris (native): pieces land, full rows clear and score, and the game ends
// when a new piece cannot spawn (#193). Input and drawing are not covered:
// the app has neither yet, so the tests set up the board directly and drive
// the gravity timer's callback.
#include "eapps_test.h"
#include "lvgl_headless.h"
#include "tetris.c"

static lv_obj_t *g_screen;

static void new_game(int piece) {
    tetris_lifecycle.deinit();
    lv_obj_clean(g_screen);
    ASSERT_TRUE(tetris_lifecycle.init(g_screen), "tetris init");
    ctx.piece = piece;
}

static int filled_cells(void) {
    int n = 0;
    for (int y = 0; y < TET_H; y++) for (int x = 0; x < TET_W; x++) n += ctx.board[y][x] != 0;
    return n;
}

/* Tick until the falling piece is replaced by the next one (or the game ends). */
static void drop(void) {
    int piece = ctx.piece;
    for (int i = 0; i < 2 * TET_H && ctx.running && ctx.piece == piece; i++) tetris_tick(ctx.timer);
    ASSERT_TRUE(ctx.piece != piece || !ctx.running, "the piece stopped falling");
}

/* Fill row y except columns [gap_from, gap_to]. */
static void fill_row(int y, int gap_from, int gap_to) {
    for (int x = 0; x < TET_W; x++) ctx.board[y][x] = (x < gap_from || x > gap_to) ? 9 : 0;
}

static void test_piece_lands(void) {
    TEST_SUITE("a falling piece locks on the floor");
    new_game(0); /* I: one row, columns 4-7 */
    drop();
    ASSERT_EQ(filled_cells(), 4, "four cells locked");
    for (int x = 4; x <= 7; x++) ASSERT_TRUE(ctx.board[TET_H - 1][x], "I lies on the bottom row");
    ASSERT_EQ(ctx.score, 0, "landing without a line scores nothing");
    ASSERT_EQ(ctx.lines, 0, "no line cleared");
    ASSERT_EQ(ctx.piece, 1, "next piece spawned");
    ASSERT_EQ(ctx.py, 0, "next piece starts at the top");
    ASSERT_TRUE(ctx.running, "game goes on");
}

static void test_piece_lands_on_stack(void) {
    TEST_SUITE("a falling piece locks on top of locked cells");
    new_game(1); /* O: columns 4-5, two rows */
    ctx.board[TET_H - 1][4] = 9;
    drop();
    ASSERT_TRUE(ctx.board[TET_H - 2][4] && ctx.board[TET_H - 3][4], "O rests on the locked cell");
    ASSERT_TRUE(ctx.board[TET_H - 2][5] && ctx.board[TET_H - 3][5], "both O columns locked");
    ASSERT_FALSE(ctx.board[TET_H - 1][5], "the gap under O stays open");
    ASSERT_EQ(filled_cells(), 5, "four new cells locked");
}

static void test_single_line(void) {
    TEST_SUITE("a full row clears and scores");
    new_game(0);
    fill_row(TET_H - 1, 4, 7);
    ctx.board[TET_H - 2][0] = 9; /* marker above the row */
    drop();
    ASSERT_EQ(ctx.lines, 1, "one line");
    ASSERT_EQ(ctx.score, 100, "single scores 100");
    ASSERT_EQ(filled_cells(), 1, "only the marker is left");
    ASSERT_TRUE(ctx.board[TET_H - 1][0], "rows above moved down");
    ASSERT_STR_EQ(lv_label_get_text(ctx.lbl_score), "Score:\n100\nLines:\n1", "label shows score and lines");
}

static void test_double_line(void) {
    TEST_SUITE("two full rows clear together");
    new_game(1); /* O fills columns 4-5 of the two bottom rows */
    fill_row(TET_H - 1, 4, 5);
    fill_row(TET_H - 2, 4, 5);
    fill_row(TET_H - 3, 0, 8); /* one cell at column 9, not full */
    drop();
    ASSERT_EQ(ctx.lines, 2, "two lines");
    ASSERT_EQ(ctx.score, 300, "double scores 300");
    ASSERT_EQ(filled_cells(), 1, "only the partial row's cell is left");
    ASSERT_TRUE(ctx.board[TET_H - 1][9], "partial row moved down two rows");
}

static void test_game_over(void) {
    TEST_SUITE("the game ends when the next piece cannot spawn");
    new_game(0);
    fill_row(1, 0, 0); /* blocks the I right under the spawn row */
    drop();
    ASSERT_TRUE(ctx.board[0][4], "I locked at the top");
    ASSERT_FALSE(ctx.running, "game over");
    ASSERT_TRUE(strstr(lv_label_get_text(ctx.lbl_score), "Game over") != NULL, "label says game over");
    int score = ctx.score, cells = filled_cells();
    tetris_tick(ctx.timer);
    ASSERT_EQ(ctx.score, score, "no scoring after game over");
    ASSERT_EQ(filled_cells(), cells, "board frozen after game over");
}

int main(void) {
    g_screen = headless_setup();
    test_piece_lands();
    test_piece_lands_on_stack();
    test_single_line();
    test_double_line();
    test_game_over();
    tetris_lifecycle.deinit();
    TEST_EXIT();
}
