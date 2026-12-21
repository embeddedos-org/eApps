// SPDX-License-Identifier: MIT
// eCalendar (native): the month lays out as 6 weeks of 7 days inside its
// frame. Before the grid had descriptors, the first layout pass crashed in
// LVGL's grid code (calc_rows found no row descriptor).
#include "eapps_test.h"
#include "lv_headless.h"
#include "ecal.c"

static int inside(const lv_area_t *in, const lv_area_t *out) {
    return in->x1 >= out->x1 && in->x2 <= out->x2 && in->y1 >= out->y1 && in->y2 <= out->y2;
}

int main(void) {
    lv_obj_t *scr = lvh_setup();
    TEST_SUITE("ecal grid layout");

    ASSERT_TRUE(ecal_lifecycle.init(scr), "init succeeds");
    lv_obj_update_layout(scr);
    lvh_advance(50); /* a full refresh, as the app would get */

    lv_obj_t *grid = lv_obj_get_parent(ctx.day_btns[0]);
    lv_area_t frame, cell, next;
    lv_obj_get_coords(grid, &frame);
    int in_frame = 1, rows_ok = 1, cols_ok = 1;
    for (int i = 0; i < 42; i++) {
        lv_obj_get_coords(ctx.day_btns[i], &cell);
        if (!inside(&cell, &frame)) in_frame = 0;
        if (i % 7 != 6) {
            lv_obj_get_coords(ctx.day_btns[i + 1], &next);
            if (next.y1 != cell.y1 || next.x1 <= cell.x2) cols_ok = 0;
        }
        if (i + 7 < 42) {
            lv_obj_get_coords(ctx.day_btns[i + 7], &next);
            if (next.x1 != cell.x1 || next.y1 <= cell.y2) rows_ok = 0;
        }
    }
    ASSERT_TRUE(cols_ok, "seven days to a week, left to right");
    ASSERT_TRUE(rows_ok, "each weekday column runs down the month");
    ASSERT_TRUE(in_frame, "all 42 day cells fit inside the month frame");
    ASSERT_TRUE(lv_obj_get_scroll_bottom(grid) <= 0, "the month does not scroll vertically");
    ASSERT_TRUE(lv_obj_get_scroll_right(grid) <= 0, "the month does not scroll horizontally");

    ecal_lifecycle.deinit();
    TEST_EXIT();
}
