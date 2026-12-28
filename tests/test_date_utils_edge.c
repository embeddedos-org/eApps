// SPDX-License-Identifier: MIT
// Edge-case and regression tests for core/common/src/date_utils.c.
// test_date_utils.c covers the common cases; this file covers the unit
// boundaries of eapps_time_ago, future times, the over-a-week date form,
// the largest durations and short output buffers.
//
// eapps_time_ago reads the wall clock, so each check uses an offset that
// still gives the same answer if the clock ticks a few seconds between
// the test's time(NULL) and the library's.
#include "eapps_test.h"
#include "eapps/date_utils.h"
#include <stdint.h>
#include <time.h>

static void check_ago(long seconds_ago, const char *expected, const char *msg) {
    char buf[64];
    memset(buf, 'X', sizeof(buf));
    eapps_time_ago(time(NULL) - seconds_ago, buf, sizeof(buf));
    ASSERT_STR_EQ(buf, expected, msg);
}

static void test_time_ago_units(void) {
    TEST_SUITE("time_ago unit boundaries");
    check_ago(0, "just now", "now");
    check_ago(30, "just now", "30 s");
    check_ago(60, "1 min ago", "exactly one minute");
    check_ago(119 - 5, "1 min ago", "under two minutes");
    check_ago(45 * 60, "45 min ago", "45 minutes");
    check_ago(3590, "59 min ago", "just under an hour");
    check_ago(3600, "1 hr ago", "exactly one hour");
    check_ago(5 * 3600 + 10, "5 hr ago", "5 hours");
    check_ago(86390, "23 hr ago", "just under a day");
    /* the one-day wording ("1 days ago") is changed by #284, so only
     * plural day counts are checked here */
    check_ago(2 * 86400 + 10, "2 days ago", "two days");
    check_ago(604790, "6 days ago", "just under a week");
}

static void test_time_ago_future(void) {
    TEST_SUITE("time_ago future times");
    /* a timestamp ahead of the clock (clock skew) is not a negative age */
    check_ago(-30, "just now", "30 s in the future");
    check_ago(-86400 * 3, "just now", "3 days in the future");
}

static void test_time_ago_old_dates(void) {
    TEST_SUITE("time_ago over a week");
    /* from a week on, the date itself is shown, formatted "%b %d, %Y" */
    time_t now = time(NULL);
    time_t then = now - 30 * 86400;
    char expected[64], got[64];
    struct tm *tm = localtime(&then);
    ASSERT_NOT_NULL_RETURN(tm, "localtime of a month ago");
    strftime(expected, sizeof(expected), "%b %d, %Y", tm);
    eapps_time_ago(then, got, sizeof(got));
    ASSERT_STR_EQ(got, expected, "30 days ago shows the date");

    then = now - 604800 - 10;
    tm = localtime(&then);
    ASSERT_NOT_NULL_RETURN(tm, "localtime of a week ago");
    strftime(expected, sizeof(expected), "%b %d, %Y", tm);
    eapps_time_ago(then, got, sizeof(got));
    ASSERT_STR_EQ(got, expected, "just over a week shows the date");
}

static void test_time_ago_buffers(void) {
    TEST_SUITE("time_ago buffers");
    char buf[16];
    memset(buf, 'X', sizeof(buf));
    eapps_time_ago(time(NULL) - 45 * 60, buf, 4);
    ASSERT_STR_EQ(buf, "45 ", "short buffer is truncated and terminated");
    ASSERT_TRUE(buf[4] == 'X', "nothing written past buf_len");

    memset(buf, 'X', sizeof(buf));
    eapps_time_ago(time(NULL), buf, 0);
    ASSERT_TRUE(buf[0] == 'X', "buf_len 0 writes nothing");

    eapps_time_ago(time(NULL), NULL, 16); /* must not crash */
    ASSERT_TRUE(1, "NULL buffer is ignored");
}

static void check_duration(uint32_t s, const char *expected, const char *msg) {
    char buf[32];
    memset(buf, 'X', sizeof(buf));
    eapps_format_duration(s, buf, sizeof(buf));
    ASSERT_STR_EQ(buf, expected, msg);
}

static void test_duration_edges(void) {
    TEST_SUITE("format_duration edges");
    check_duration(1, "0:01", "one second");
    check_duration(59, "0:59", "59 seconds");
    check_duration(60, "1:00", "one minute");
    check_duration(3599, "59:59", "largest m:ss value");
    check_duration(3600, "1:00:00", "first h:mm:ss value");
    check_duration(36000, "10:00:00", "two-digit hours");
    check_duration(86400, "24:00:00", "a day stays in hours");
    check_duration(360000, "100:00:00", "three-digit hours");
    check_duration(UINT32_MAX, "1193046:28:15", "UINT32_MAX seconds");
}

static void test_duration_buffers(void) {
    TEST_SUITE("format_duration buffers");
    char buf[16];
    memset(buf, 'X', sizeof(buf));
    eapps_format_duration(3661, buf, 5);
    ASSERT_STR_EQ(buf, "1:01", "short buffer is truncated and terminated");
    ASSERT_TRUE(buf[5] == 'X', "nothing written past buf_len");

    memset(buf, 'X', sizeof(buf));
    eapps_format_duration(3661, buf, 0);
    ASSERT_TRUE(buf[0] == 'X', "buf_len 0 writes nothing");

    eapps_format_duration(3661, NULL, 16); /* must not crash */
    ASSERT_TRUE(1, "NULL buffer is ignored");
}

static void test_date_format_edges(void) {
    TEST_SUITE("date_format edges");
    char buf[32];
    /* 2001-09-09 01:46:40 UTC: 2001-09-08 or -09 in every zone, year 2001 */
    time_t t = 1000000000;

    eapps_date_format(t, "%Y", buf, sizeof(buf));
    ASSERT_STR_EQ(buf, "2001", "year of a fixed timestamp");

    eapps_date_format(t, "%m", buf, sizeof(buf));
    ASSERT_STR_EQ(buf, "09", "month of a fixed timestamp");

    eapps_date_format(t, "plain text", buf, sizeof(buf));
    ASSERT_STR_EQ(buf, "plain text", "format without conversions is copied");

    strcpy(buf, "keep");
    eapps_date_format(t, NULL, buf, sizeof(buf));
    ASSERT_STR_EQ(buf, "", "NULL format gives empty string");

    memset(buf, 'X', sizeof(buf));
    eapps_date_format(t, "%Y", buf, 0);
    ASSERT_TRUE(buf[0] == 'X', "buf_len 0 writes nothing");

    eapps_date_format(t, "%Y", NULL, sizeof(buf)); /* must not crash */
    ASSERT_TRUE(1, "NULL buffer is ignored");
    /* A result that does not fit the buffer is left to #281. */
}

int main(void) {
    printf("eApps date_utils edge-case tests\n");
    test_time_ago_units();
    test_time_ago_future();
    test_time_ago_old_dates();
    test_time_ago_buffers();
    test_duration_edges();
    test_duration_buffers();
    test_date_format_edges();
    TEST_EXIT();
}
