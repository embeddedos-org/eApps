// SPDX-License-Identifier: MIT
// eClock (native): the clock face shows the system time and date, and the
// timer keeps it current.
#include "eapps_test.h"
#include "eapps/date_utils.h"
#include <time.h>
#include "lv_headless.h"
#include "eclock.c"

/* The label must match the system clock read just before or just after it was
 * set, so a second boundary between the two reads does not fail the test. */
static int label_is_now(lv_obj_t *label, const char *fmt, time_t before, time_t after) {
    char a[48], b[48];
    eapps_date_format(before, fmt, a, sizeof(a));
    eapps_date_format(after, fmt, b, sizeof(b));
    const char *got = lv_label_get_text(label);
    if (strcmp(got, a) != 0 && strcmp(got, b) != 0) {
        fprintf(stderr, "  label '%s', clock '%s' / '%s'\n", got, a, b);
        return 0;
    }
    return 1;
}

int main(void) {
    lv_obj_t *scr = lvh_setup();
    TEST_SUITE("eclock time and date");

    time_t before = time(NULL);
    ASSERT_TRUE(eclock_lifecycle.init(scr), "init succeeds");
    time_t after = time(NULL);
    ASSERT_TRUE(label_is_now(ctx.label_time, "%H:%M:%S", before, after), "init shows the current time");
    ASSERT_TRUE(label_is_now(ctx.label_date, "%a, %d %b %Y", before, after), "init shows the current date");

    /* Put a stale value on the face; the next timer tick must replace it. */
    lv_label_set_text(ctx.label_time, "00:00:00");
    lv_label_set_text(ctx.label_date, "Wed, 28 May 2025");
    before = time(NULL);
    lvh_advance(200);
    after = time(NULL);
    ASSERT_TRUE(label_is_now(ctx.label_time, "%H:%M:%S", before, after), "timer refreshes the time");
    ASSERT_TRUE(label_is_now(ctx.label_date, "%a, %d %b %Y", before, after), "timer refreshes the date");

    eclock_lifecycle.deinit();
    TEST_EXIT();
}
