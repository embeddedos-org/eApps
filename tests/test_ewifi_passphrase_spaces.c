// SPDX-License-Identifier: MIT
// Copyright (c) 2026 EoS Project

/**
 * @file test_ewifi_passphrase_spaces.c
 * @brief Regression test: saved passphrases keep leading and trailing spaces.
 *
 * A WPA passphrase may start or end with a space. The readers ran the
 * password line through trim(), which drops spaces at both ends, so
 * "  pass with spaces  " came back as "pass with spaces" and a reconnect
 * with the imported value used the wrong key. Only the line ending may go.
 *
 * Built once per OS branch: tests/CMakeLists.txt defines one of
 * EWIFI_FAKE_OS_WINDOWS, EWIFI_FAKE_OS_LINUX or EWIFI_FAKE_OS_MACOS.
 */

#include "eapps_test.h"
#include "ewifi_fake_popen.h"

#define SPACED "  pass with spaces  "

#if defined(EWIFI_FAKE_OS_WINDOWS)
#define OS_NAME "Windows"
#define LIST_MATCH "show profiles"
#define LIST_OUTPUT "User profiles\n-------------\n    All User Profile     : Cafe\r\n"
#define KEY_MATCH "show profile name=\"Cafe\""
#define KEY_OUTPUT "Security settings\r\n-----------------\r\n" \
                   "    Authentication         : WPA2-Personal\r\n" \
                   "    Key Content            : " SPACED "\r\n"
#elif defined(EWIFI_FAKE_OS_LINUX)
#define OS_NAME "Linux"
#define LIST_MATCH "NAME,TYPE"
#define LIST_OUTPUT "Cafe:802-11-wireless\n"
#define KEY_MATCH "802-11-wireless-security.psk"
#define KEY_OUTPUT SPACED "\n"
#elif defined(EWIFI_FAKE_OS_MACOS)
#define OS_NAME "macOS"
#define LIST_MATCH "networksetup -listpreferredwirelessnetworks"
#define LIST_OUTPUT "Cafe\n"
#define KEY_MATCH "-a 'Cafe' -w"
#define KEY_OUTPUT SPACED "\n"
#endif

static void test_single_ssid_keeps_spaces(void)
{
    ewifi_saved_cred_t cred;
    fake_reset();
    fake_on(KEY_MATCH, KEY_OUTPUT);

    ASSERT_TRUE(ewifi_extract_password_for_ssid("Cafe", &cred), "password found");
    ASSERT_STR_EQ(cred.password, SPACED, "single SSID: spaces at both ends kept, line ending dropped");
}

static void test_saved_list_keeps_spaces(void)
{
    ewifi_saved_cred_t creds[2];
    fake_reset();
    fake_on(LIST_MATCH, LIST_OUTPUT);
    fake_on(KEY_MATCH, KEY_OUTPUT);

    int n = ewifi_extract_saved_passwords(creds, 2);
    ASSERT_EQ(n, 1, "one saved network listed");
    ASSERT_STR_EQ(creds[0].ssid, "Cafe", "saved network name");
    ASSERT_STR_EQ(creds[0].password, SPACED, "saved list: spaces at both ends kept, line ending dropped");
}

int main(void)
{
    TEST_SUITE("eWiFi passphrase spaces (" OS_NAME ")");
    test_single_ssid_keeps_spaces();
    test_saved_list_keeps_spaces();
    TEST_EXIT();
}
