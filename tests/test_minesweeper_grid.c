// SPDX-License-Identifier: MIT
// Minesweeper (native): the board lays out as a 9x9 grid inside its frame.
// Before the grid had descriptors, the first layout pass crashed in LVGL's
// grid code (calc_rows found no row descriptor).
#include "eapps_test.h"
#include "lv_headless.h"
#include "minesweeper.c"

static int inside(const lv_area_t *in, const lv_area_t *out) {
    return in->x1 >= out->x1 && in->x2 <= out->x2 && in->y1 >= out->y1 && in->y2 <= out->y2;
}

int main(void) {
    lv_obj_t *scr = lvh_setup();
    TEST_SUITE("minesweeper grid layout");

    ASSERT_TRUE(minesweeper_lifecycle.init(scr), "init succeeds");
    lv_obj_update_layout(scr);
    lvh_advance(50); /* a full refresh, as the app would get */

    lv_obj_t *grid = lv_obj_get_parent(ctx.btns[0][0]);
    lv_area_t frame, cell, next;
    lv_obj_get_coords(grid, &frame);
    int in_frame = 1, rows_ok = 1, cols_ok = 1;
    for (int r = 0; r < MS_H; r++) {
        for (int c = 0; c < MS_W; c++) {
            lv_obj_get_coords(ctx.btns[r][c], &cell);
            if (!inside(&cell, &frame)) in_frame = 0;
            if (c + 1 < MS_W) {
                lv_obj_get_coords(ctx.btns[r][c + 1], &next);
                if (next.y1 != cell.y1 || next.x1 <= cell.x2) cols_ok = 0;
            }
            if (r + 1 < MS_H) {
                lv_obj_get_coords(ctx.btns[r + 1][c], &next);
                if (next.x1 != cell.x1 || next.y1 <= cell.y2) rows_ok = 0;
            }
        }
    }
    ASSERT_TRUE(cols_ok, "each row's cells sit side by side, left to right");
    ASSERT_TRUE(rows_ok, "each column's cells sit one above the other, top to bottom");
    ASSERT_TRUE(in_frame, "all 81 cells fit inside the board frame");
    ASSERT_TRUE(lv_obj_get_scroll_bottom(grid) <= 0, "the board does not scroll vertically");
    ASSERT_TRUE(lv_obj_get_scroll_right(grid) <= 0, "the board does not scroll horizontally");

    minesweeper_lifecycle.deinit();
    TEST_EXIT();
}
