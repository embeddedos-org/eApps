// SPDX-License-Identifier: MIT
// core/platform on the host it is built for: system info, the millisecond
// tick, keep-awake, and that strings are always NUL-terminated in the buffer
// the caller gives. The clipboard and process launch are left out on purpose:
// they change the user's clipboard or run a shell.
#include "eapps_test.h"
#include "eapps/platform.h"

#include <time.h>

static int terminated_within(const char *buf, int len) {
    for (int i = 0; i < len; i++)
        if (buf[i] == '\0') return 1;
    return 0;
}

static void test_os_name(void) {
    TEST_SUITE("OS name");
    char buf[64];
    memset(buf, 'X', sizeof(buf));
    eapps_sysinfo_os(buf, (int)sizeof(buf));
#if defined(_WIN32)
    ASSERT_STR_EQ(buf, "Windows", "OS name on Windows");
#elif defined(__APPLE__)
    ASSERT_STR_EQ(buf, "macOS", "OS name on macOS");
#elif defined(__linux__)
    ASSERT_STR_EQ(buf, "Linux", "OS name on Linux");
#else
    ASSERT_TRUE(buf[0] != '\0', "OS name is not empty");
#endif
    char small[4];
    memset(small, 'X', sizeof(small));
    eapps_sysinfo_os(small, (int)sizeof(small));
    ASSERT_TRUE(terminated_within(small, (int)sizeof(small)), "a short buffer is still terminated");
    ASSERT_EQ((int)strlen(small), 3, "a short buffer is filled up to its last byte");
}

static void test_hostname(void) {
    TEST_SUITE("host name");
    char buf[256];
    memset(buf, 'X', sizeof(buf));
    eapps_sysinfo_hostname(buf, (int)sizeof(buf));
    ASSERT_TRUE(terminated_within(buf, (int)sizeof(buf)), "host name is terminated");
    ASSERT_GT((int)strlen(buf), 0, "host name is not empty");

    /* A buffer too small for any real host name: the result may be cut short
     * or empty, but it must be terminated inside the buffer and must not be
     * the caller's old bytes. */
    char tiny[2];
    memset(tiny, 'X', sizeof(tiny));
    eapps_sysinfo_hostname(tiny, (int)sizeof(tiny));
    ASSERT_TRUE(terminated_within(tiny, (int)sizeof(tiny)), "host name in a 2-byte buffer is terminated");
    ASSERT_TRUE(tiny[0] != 'X', "a 2-byte buffer does not keep the caller's old bytes");
}

static void test_counts(void) {
    TEST_SUITE("CPU and RAM");
    ASSERT_GTE(eapps_sysinfo_cpu_count(), 1, "at least one CPU");
    ASSERT_LT(eapps_sysinfo_cpu_count(), 100000, "CPU count is sane");
    uint64_t ram = eapps_sysinfo_ram_total();
    ASSERT_TRUE(ram >= 64ull * 1024 * 1024, "at least 64 MiB of RAM reported");
    ASSERT_TRUE(ram < (1ull << 50), "RAM below 1 PiB");
}

static void test_tick(void) {
    TEST_SUITE("millisecond tick");
    uint32_t prev = eapps_tick_get_ms();
    int backwards = 0;
    for (int i = 0; i < 100000; i++) {
        uint32_t now = eapps_tick_get_ms();
        if (now < prev) backwards++;
        prev = now;
    }
    ASSERT_EQ(backwards, 0, "tick never goes backwards");

    /* Spin on the C clock (process time) until 50 ms have been used. The
     * tick is wall time, so it must have moved forward by about as much. */
    uint32_t start = eapps_tick_get_ms();
    clock_t c0 = clock();
    while ((double)(clock() - c0) / CLOCKS_PER_SEC < 0.05) { }
    uint32_t moved = eapps_tick_get_ms() - start;
    ASSERT_GTE(moved, 20u, "tick advances in milliseconds, not seconds or ticks");
    ASSERT_LT(moved, 5000u, "tick does not run fast");
}

static void test_keepawake(void) {
    TEST_SUITE("keep awake");
    eapps_keepawake_enable();
    eapps_keepawake_enable();
    eapps_keepawake_disable();
    eapps_keepawake_disable();
    ASSERT_TRUE(true, "enable and disable can be called repeatedly");
}

int main(void) {
    test_os_name();
    test_hostname();
    test_counts();
    test_tick();
    test_keepawake();
    TEST_EXIT();
}
