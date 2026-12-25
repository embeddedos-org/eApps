// SPDX-License-Identifier: MIT
// eCalendar (native): the app opens on the current month. It used to show
// May 2025 for ever, with 31 days and day 1 in the fourth cell, whatever the
// date was. The test #includes ecal.c and replaces time() so it can open the
// app on chosen dates; the expected weekday comes from mktime().
#include "eapps_test.h"
#include "lvgl.h"
#include <time.h>

static time_t fake_now;
static time_t fake_time(time_t *t) {
    if (t) *t = fake_now;
    return fake_now;
}
#define time(t) fake_time(t)
#include "ecal.c"
#undef time

#define HL_W 480
#define HL_H 320
static uint8_t hl_fb[HL_W * HL_H * 4];
static void hl_flush(lv_display_t *d, const lv_area_t *a, uint8_t *px) {
    (void)a; (void)px;
    lv_display_flush_ready(d);
}

static const char *cell_text(int i) {
    return lv_label_get_text(lv_obj_get_child(ctx.day_btns[i], 0));
}

/* Open the app on year-month-day (local noon) and check header and cells. */
static void check_month(int year, int month, int day, int days_in_month) {
    struct tm tm;
    memset(&tm, 0, sizeof(tm));
    tm.tm_year = year - 1900; tm.tm_mon = month - 1; tm.tm_mday = 1;
    tm.tm_hour = 12; tm.tm_isdst = -1;
    mktime(&tm);
    int first_wday = tm.tm_wday; /* 0 = Sunday */
    tm.tm_mday = day; tm.tm_hour = 12; tm.tm_isdst = -1;
    fake_now = mktime(&tm);

    lv_obj_t *parent = lv_obj_create(lv_screen_active());
    lv_obj_set_size(parent, HL_W, HL_H);
    char msg[96], want[32];
    snprintf(msg, sizeof(msg), "%04d-%02d: init succeeds", year, month);
    ASSERT_TRUE(ecal_lifecycle.init(parent), msg);

    snprintf(want, sizeof(want), "%s %d", MONTHS[month - 1], year);
    snprintf(msg, sizeof(msg), "%04d-%02d: header reads \"%s\" (got \"%s\")",
             year, month, want, lv_label_get_text(ctx.lbl_header));
    ASSERT_TRUE(strcmp(lv_label_get_text(ctx.lbl_header), want) == 0, msg);

    int cells_ok = 1;
    for (int i = 0; i < 42; i++) {
        int d = i - first_wday + 1;
        char exp[4] = "";
        if (d >= 1 && d <= days_in_month) snprintf(exp, sizeof(exp), "%d", d);
        if (strcmp(cell_text(i), exp) != 0) {
            fprintf(stderr, "  %04d-%02d cell %d: got \"%s\", expected \"%s\"\n",
                    year, month, i, cell_text(i), exp);
            cells_ok = 0;
        }
    }
    snprintf(msg, sizeof(msg), "%04d-%02d: day 1 under weekday %d, %d days",
             year, month, first_wday, days_in_month);
    ASSERT_TRUE(cells_ok, msg);

    ecal_lifecycle.deinit();
    lv_obj_delete(parent);
}

int main(void) {
    lv_init();
    lv_display_t *d = lv_display_create(HL_W, HL_H);
    lv_display_set_flush_cb(d, hl_flush);
    lv_display_set_buffers(d, hl_fb, NULL, sizeof(hl_fb), LV_DISPLAY_RENDER_MODE_PARTIAL);

    TEST_SUITE("ecal opens on the current month");
    check_month(2025, 5, 28, 31);  /* the month the app used to hard-code */
    check_month(2026, 12, 24, 31);
    check_month(2024, 2, 10, 29);  /* leap year */
    check_month(2023, 2, 10, 28);
    check_month(2000, 2, 1, 29);   /* divisible by 400: leap */
    check_month(2026, 2, 1, 28);   /* 1 Feb 2026 is a Sunday: day 1 in cell 0 */
    check_month(2026, 8, 31, 31);  /* 1 Aug 2026 is a Saturday: six weeks */
    TEST_EXIT();
}
