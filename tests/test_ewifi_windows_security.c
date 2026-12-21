// SPDX-License-Identifier: MIT
// Copyright (c) 2026 EoS Project

/**
 * @file test_ewifi_windows_security.c
 * @brief Regression test: Windows saved profiles get their security type from
 *        the netsh Authentication line.
 *
 * `netsh wlan show profile name=X key=clear` prints "Authentication" before
 * "Cipher". The first of the two used to set the security type, and in the
 * standard layout that was `Cipher : CCMP`, which names no security type, so
 * every WPA2 profile was reported as Open.
 *
 * The canned output follows the English netsh layout; it was not captured on
 * a Windows host.
 */

#include "eapps_test.h"

#define EWIFI_FAKE_OS_WINDOWS 1
#include "ewifi_fake_popen.h"

/* The "Security settings" block of a profile, with one Authentication/Cipher
 * pair per line pair given. */
#define NETSH_PROFILE(name, security_lines)                                  \
    "Profile " name " on interface Wi-Fi:\n"                                 \
    "=================================================================\n\n" \
    "Applied: All User Profile\n\n"                                          \
    "Profile information\n-------------------\n"                             \
    "    Version                : 1\n"                                       \
    "    Type                   : Wireless LAN\n"                            \
    "    Name                   : " name "\n\n"                              \
    "Connectivity settings\n---------------------\n"                         \
    "    Number of SSIDs        : 1\n"                                       \
    "    SSID name              : \"" name "\"\n"                            \
    "    Network type           : Infrastructure\n\n"                        \
    "Security settings\n-----------------\n"                                 \
    security_lines

static ewifi_saved_cred_t read_profile(const char *name, const char *netsh_output)
{
    ewifi_saved_cred_t cred;
    fake_reset();
    fake_on("show profile name=", netsh_output);
    memset(&cred, 0xA5, sizeof(cred));
    ewifi_extract_password_for_ssid(name, &cred);
    return cred;
}

static void test_wpa2_personal(void)
{
    ewifi_saved_cred_t c = read_profile("HomeNetwork", NETSH_PROFILE("HomeNetwork",
        "    Authentication         : WPA2-Personal\n"
        "    Cipher                 : CCMP\n"
        "    Authentication         : WPA2-Personal\n"
        "    Cipher                 : GCMP\n"
        "    Security key           : Present\n"
        "    Key Content            : correct-horse\n"));

    ASSERT_STR_EQ(c.auth_type, "WPA2-Personal", "auth_type from Authentication");
    ASSERT_EQ(c.security, EWIFI_SEC_WPA2_PSK, "WPA2-Personal profile is WPA2-PSK, not Open");
    ASSERT_STR_EQ(c.password, "correct-horse", "key content read back");
}

static void test_wpa3_personal(void)
{
    ewifi_saved_cred_t c = read_profile("Lab", NETSH_PROFILE("Lab",
        "    Authentication         : WPA3-Personal\n"
        "    Cipher                 : CCMP\n"
        "    Security key           : Present\n"
        "    Key Content            : lab-pass-0001\n"));

    ASSERT_EQ(c.security, EWIFI_SEC_WPA3_SAE, "WPA3-Personal profile is WPA3-SAE");
}

static void test_wpa2_enterprise(void)
{
    ewifi_saved_cred_t c = read_profile("Corp", NETSH_PROFILE("Corp",
        "    Authentication         : WPA2-Enterprise\n"
        "    Cipher                 : CCMP\n"
        "    Security key           : Absent\n"));

    ASSERT_EQ(c.security, EWIFI_SEC_WPA2_ENT, "WPA2-Enterprise profile is WPA2-Enterprise");
}

static void test_wep(void)
{
    ewifi_saved_cred_t c = read_profile("OldRouter", NETSH_PROFILE("OldRouter",
        "    Authentication         : Open\n"
        "    Cipher                 : WEP\n"
        "    Security key           : Present\n"
        "    Key Content            : abcde\n"));

    ASSERT_EQ(c.security, EWIFI_SEC_WEP, "Open authentication with WEP cipher is WEP");
}

static void test_open(void)
{
    ewifi_saved_cred_t c = read_profile("Cafe", NETSH_PROFILE("Cafe",
        "    Authentication         : Open\n"
        "    Cipher                 : None\n"
        "    Security key           : Absent\n"));

    ASSERT_EQ(c.security, EWIFI_SEC_OPEN, "open profile stays Open");
}

int main(void)
{
    TEST_SUITE("eWiFi Windows profile security");
    test_wpa2_personal();
    test_wpa3_personal();
    test_wpa2_enterprise();
    test_wep();
    test_open();
    TEST_EXIT();
}
