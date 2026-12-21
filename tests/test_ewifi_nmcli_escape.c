// SPDX-License-Identifier: MIT
// Copyright (c) 2026 EoS Project

/**
 * @file test_ewifi_nmcli_escape.c
 * @brief Regression test: Linux connection names keep nmcli-escaped colons.
 *
 * `nmcli -t -f NAME,TYPE connection show` writes a ':' inside a name as
 * "\:" and a '\' as "\\". The name used to end at the first ':', so
 * "Cafe:Guest" became "Cafe\" and its password was looked up under that.
 */

#include "eapps_test.h"

#define EWIFI_FAKE_OS_LINUX 1
#include "ewifi_fake_popen.h"

static void test_escaped_colon_in_name(void)
{
    fake_reset();
    fake_on("NAME,TYPE",
            "Cafe\\:Guest:802-11-wireless\n"
            "Wired connection 1:802-3-ethernet\n"
            "back\\\\slash:802-11-wireless\n");
    fake_on("psk connection show 'Cafe:Guest'", "guest-pass-77\n");
    fake_on("psk connection show 'back\\slash'", "slash-pass-88\n");

    ewifi_saved_cred_t creds[4];
    int n = ewifi_extract_saved_passwords(creds, 4);

    ASSERT_EQ(n, 2, "two wireless connections are listed");
    ASSERT_STR_EQ(creds[0].ssid, "Cafe:Guest", "escaped colon is part of the name");
    ASSERT_TRUE(creds[0].password_found, "password found for the name with a colon");
    ASSERT_STR_EQ(creds[0].password, "guest-pass-77", "password read back");
    ASSERT_STR_EQ(creds[1].ssid, "back\\slash", "escaped backslash is unescaped");
    ASSERT_TRUE(creds[1].password_found, "password found for the name with a backslash");
}

static void test_single_field_reads_unescaped(void)
{
    fake_reset();
    fake_on("NAME,TYPE", "Home:802-11-wireless\n");
    ewifi_saved_cred_t creds[2];
    ewifi_extract_saved_passwords(creds, 2);
    ASSERT_TRUE(fake_ran("--escape no -s -g 802-11-wireless-security.psk"),
                "list: psk is read with --escape no");
    ASSERT_TRUE(fake_ran("--escape no -g 802-11-wireless-security.key-mgmt"),
                "list: key-mgmt is read with --escape no");

    fake_reset();
    ewifi_saved_cred_t one;
    ewifi_extract_password_for_ssid("Home", &one);
    ASSERT_TRUE(fake_ran("--escape no -s -g 802-11-wireless-security.psk"),
                "single SSID: psk is read with --escape no");
}

int main(void)
{
    TEST_SUITE("eWiFi Linux nmcli escaping");
    test_escaped_colon_in_name();
    test_single_field_reads_unescaped();
    TEST_EXIT();
}
