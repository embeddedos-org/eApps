// SPDX-License-Identifier: MIT
// Edge-case and regression tests for core/common/src/math_utils.c.
// test_math_utils.c covers the common cases; this file covers the limits:
// INT_MIN/INT_MAX, reversed ranges, unit boundaries of the file-size
// formatter, tiny output buffers and the random-range bounds.
#include "eapps_test.h"
#include "eapps/math_utils.h"
#include <limits.h>
#include <stdint.h>

static void test_clamp_edges(void) {
    TEST_SUITE("clamp edges");
    ASSERT_EQ(eapps_clamp(INT_MIN, -5, 5), -5, "INT_MIN clamps to min");
    ASSERT_EQ(eapps_clamp(INT_MAX, -5, 5), 5, "INT_MAX clamps to max");
    ASSERT_EQ(eapps_clamp(7, 7, 7), 7, "empty range keeps the only value");
    ASSERT_EQ(eapps_clamp(3, 7, 7), 7, "below a one-value range");
    ASSERT_EQ(eapps_clamp(9, 7, 7), 7, "above a one-value range");
    ASSERT_EQ(eapps_clamp(0, INT_MIN, INT_MAX), 0, "full int range keeps value");
    ASSERT_EQ(eapps_clamp(-10, -20, -15), -15, "negative range, above");
    ASSERT_EQ(eapps_clamp(-30, -20, -15), -20, "negative range, below");

    ASSERT_FLOAT_EQ(eapps_clampf(1.5f, 0.0f, 1.0f), 1.0f, 0.0, "clampf above");
    ASSERT_FLOAT_EQ(eapps_clampf(-0.5f, 0.0f, 1.0f), 0.0f, 0.0, "clampf below");
    ASSERT_FLOAT_EQ(eapps_clampf(0.25f, 0.0f, 1.0f), 0.25f, 0.0, "clampf inside");
    ASSERT_FLOAT_EQ(eapps_clampf(1.0f, 0.0f, 1.0f), 1.0f, 0.0, "clampf on max");
    ASSERT_FLOAT_EQ(eapps_clampf(-1e30f, -1.0f, 1.0f), -1.0f, 0.0, "clampf huge negative");
}

static void test_lerp_and_map(void) {
    TEST_SUITE("lerp and map");
    ASSERT_FLOAT_EQ(eapps_lerp(10.0f, 20.0f, 0.25f), 12.5f, 1e-6, "lerp quarter");
    ASSERT_FLOAT_EQ(eapps_lerp(20.0f, 10.0f, 0.25f), 17.5f, 1e-6, "lerp downward");
    ASSERT_FLOAT_EQ(eapps_lerp(0.0f, 10.0f, 2.0f), 20.0f, 1e-6, "lerp extrapolates past 1");
    ASSERT_FLOAT_EQ(eapps_lerp(0.0f, 10.0f, -1.0f), -10.0f, 1e-6, "lerp extrapolates below 0");
    ASSERT_FLOAT_EQ(eapps_lerp(5.0f, 5.0f, 0.7f), 5.0f, 1e-6, "lerp equal ends");

    ASSERT_FLOAT_EQ(eapps_map(5.0f, 0.0f, 10.0f, 0.0f, 100.0f), 50.0f, 1e-4, "map middle");
    ASSERT_FLOAT_EQ(eapps_map(0.0f, 0.0f, 10.0f, 0.0f, 100.0f), 0.0f, 1e-4, "map low end");
    ASSERT_FLOAT_EQ(eapps_map(10.0f, 0.0f, 10.0f, 0.0f, 100.0f), 100.0f, 1e-4, "map high end");
    ASSERT_FLOAT_EQ(eapps_map(2.0f, 0.0f, 10.0f, 100.0f, 0.0f), 80.0f, 1e-4, "map onto reversed range");
    ASSERT_FLOAT_EQ(eapps_map(8.0f, 10.0f, 0.0f, 0.0f, 1.0f), 0.2f, 1e-6, "map from reversed range");
    ASSERT_FLOAT_EQ(eapps_map(15.0f, 0.0f, 10.0f, 0.0f, 1.0f), 1.5f, 1e-6, "map does not clamp");
    ASSERT_FLOAT_EQ(eapps_map(-5.0f, -10.0f, 0.0f, 0.0f, 1.0f), 0.5f, 1e-6, "map negative input range");

    /* a zero-width input range must not divide by zero */
    float r = eapps_map(3.0f, 4.0f, 4.0f, 7.0f, 9.0f);
    ASSERT_FLOAT_EQ(r, 7.0f, 0.0, "zero-width input range gives out_min");
}

static void test_angles(void) {
    TEST_SUITE("angle conversion");
    ASSERT_FLOAT_EQ(eapps_deg_to_rad(180.0f), 3.14159265f, 1e-6, "180 deg = pi");
    ASSERT_FLOAT_EQ(eapps_deg_to_rad(-90.0f), -1.57079633f, 1e-6, "-90 deg");
    ASSERT_FLOAT_EQ(eapps_deg_to_rad(0.0f), 0.0f, 0.0, "0 deg");
    ASSERT_FLOAT_EQ(eapps_rad_to_deg(3.14159265f), 180.0f, 1e-4, "pi = 180 deg");
    ASSERT_FLOAT_EQ(eapps_rad_to_deg(1.0f), 57.2957795f, 1e-4, "1 rad");
    ASSERT_FLOAT_EQ(eapps_rad_to_deg(eapps_deg_to_rad(720.0f)), 720.0f, 1e-3, "round trip 720");
}

static void check_size(uint64_t bytes, const char *expected, const char *msg) {
    char buf[32];
    memset(buf, 'X', sizeof(buf));
    eapps_format_file_size(bytes, buf, sizeof(buf));
    ASSERT_STR_EQ(buf, expected, msg);
}

static void test_file_size_boundaries(void) {
    TEST_SUITE("format_file_size boundaries");
    check_size(0, "0 B", "zero bytes");
    check_size(1, "1 B", "one byte");
    check_size(1023, "1023 B", "largest byte count");
    check_size(1024, "1.0 KB", "first KB");
    check_size(1048575, "1.0 MB", "one byte under 1 MB rounds into MB, not 1024.0 KB");
    check_size(1048576, "1.0 MB", "exactly 1 MB");
    check_size((uint64_t)1 << 30, "1.0 GB", "exactly 1 GB");
    check_size((uint64_t)1 << 40, "1.0 TB", "exactly 1 TB");
    check_size((uint64_t)5 << 40, "5.0 TB", "5 TB");
    /* TB is the largest unit, so bigger sizes stay in TB */
    check_size((uint64_t)1 << 50, "1024.0 TB", "1 PB is printed in TB");
    check_size(UINT64_MAX, "16777216.0 TB", "UINT64_MAX");
}

static void test_file_size_buffers(void) {
    TEST_SUITE("format_file_size buffers");
    char buf[8];

    /* a short buffer is truncated but always terminated */
    memset(buf, 'X', sizeof(buf));
    eapps_format_file_size(1536, buf, 4);
    ASSERT_STR_EQ(buf, "1.5", "truncated to buf_len-1 characters");
    ASSERT_TRUE(buf[4] == 'X', "nothing written past buf_len");

    memset(buf, 'X', sizeof(buf));
    eapps_format_file_size(1536, buf, 1);
    ASSERT_STR_EQ(buf, "", "buf_len 1 gives empty string");

    memset(buf, 'X', sizeof(buf));
    eapps_format_file_size(1536, buf, 0);
    ASSERT_TRUE(buf[0] == 'X', "buf_len 0 writes nothing");

    eapps_format_file_size(1536, NULL, 8); /* must not crash */
    ASSERT_TRUE(1, "NULL buffer is ignored");
}

static void test_rand_range_bounds(void) {
    TEST_SUITE("rand_range bounds");
    srand(12345);

    ASSERT_EQ(eapps_rand_range(4, 4), 4, "one-value range");
    ASSERT_EQ(eapps_rand_range(9, 2), 9, "reversed range returns min");
    ASSERT_EQ(eapps_rand_range(-3, -3), -3, "negative one-value range");

    /* both ends of a small range are reachable and nothing falls outside */
    int seen[6] = {0};
    int outside = 0;
    for (int i = 0; i < 2000; i++) {
        int v = eapps_rand_range(-2, 3);
        if (v < -2 || v > 3) outside++;
        else seen[v + 2] = 1;
    }
    ASSERT_EQ(outside, 0, "values stay in [-2, 3]");
    int all = 1;
    for (int i = 0; i < 6; i++) all &= seen[i];
    ASSERT_TRUE(all, "every value in [-2, 3] occurs in 2000 draws");
    /* Ranges whose span overflows int (0..INT_MAX, INT_MIN..INT_MAX) are
     * left to #282, which fixes that overflow. */
}

int main(void) {
    printf("eApps math_utils edge-case tests\n");
    test_clamp_edges();
    test_lerp_and_map();
    test_angles();
    test_file_size_boundaries();
    test_file_size_buffers();
    test_rand_range_bounds();
    TEST_EXIT();
}
