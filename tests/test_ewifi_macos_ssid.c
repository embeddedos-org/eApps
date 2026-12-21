// SPDX-License-Identifier: MIT
// Copyright (c) 2026 EoS Project

/**
 * @file test_ewifi_macos_ssid.c
 * @brief Regression test: macOS preferred-network names keep no leading tab.
 *
 * `networksetup -listpreferredwirelessnetworks en0 | tail -n +2` prints each
 * saved network as a tab followed by its name. The tab used to stay in the
 * SSID, so the keychain was asked for "\tHomeNetwork" and no password was
 * ever found.
 */

#include "eapps_test.h"

#define EWIFI_FAKE_OS_MACOS 1
#include "ewifi_fake_popen.h"

static void test_preferred_networks_drop_tab(void)
{
    fake_reset();
    fake_on("networksetup -listpreferredwirelessnetworks",
            "\tHomeNetwork\n\tOffice\n");
    fake_on("-a 'HomeNetwork'", "correct-horse\n");
    fake_on("-a 'Office'", "office-secret\n");

    ewifi_saved_cred_t creds[4];
    int n = ewifi_extract_saved_passwords(creds, 4);

    ASSERT_EQ(n, 2, "two preferred networks are listed");
    ASSERT_STR_EQ(creds[0].ssid, "HomeNetwork", "first SSID has no leading tab");
    ASSERT_STR_EQ(creds[1].ssid, "Office", "second SSID has no leading tab");
    ASSERT_TRUE(fake_ran("-a 'HomeNetwork' -w"),
                "keychain is queried for the bare SSID");
    ASSERT_TRUE(creds[0].password_found, "first password is found");
    ASSERT_STR_EQ(creds[0].password, "correct-horse", "first password read back");
    ASSERT_TRUE(creds[1].password_found, "second password is found");
    ASSERT_STR_EQ(creds[1].password, "office-secret", "second password read back");
}

static void test_blank_line_skipped(void)
{
    fake_reset();
    fake_on("networksetup -listpreferredwirelessnetworks", "\t\n\tCafe\n");
    fake_on("-a 'Cafe'", "latte-1234\n");

    ewifi_saved_cred_t creds[4];
    int n = ewifi_extract_saved_passwords(creds, 4);

    ASSERT_EQ(n, 1, "a line holding only the tab is not a network");
    ASSERT_STR_EQ(creds[0].ssid, "Cafe", "the real network is kept");
}

int main(void)
{
    TEST_SUITE("eWiFi macOS saved networks");
    test_preferred_networks_drop_tab();
    test_blank_line_skipped();
    TEST_EXIT();
}
