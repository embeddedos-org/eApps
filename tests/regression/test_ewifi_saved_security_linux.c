// SPDX-License-Identifier: MIT
// eWiFi (Linux): a saved network must have the security type of its profile.
#include "eapps_test.h"
#include "../../apps/ewifi/ewifi.h"
#include "../../apps/ewifi/ewifi_shellsafe.c"

/* popen() answers from here, so no command runs and the machine's own passwords
 * are not read. The Linux branch is compiled on every platform. */
static FILE *fake_popen(const char *cmd, const char *mode);
#undef _WIN32
#undef __APPLE__
#undef __linux__
#define __linux__ 1
#undef popen
#undef pclose
#define popen fake_popen
#define pclose fclose
#include "../../apps/ewifi/ewifi_passwords.c"
#undef popen
#undef pclose

static FILE *answer(const char *text) {
    FILE *f = tmpfile();
    if (f) { fputs(text, f); rewind(f); }
    return f;
}

static const char *key_mgmt;

static FILE *fake_popen(const char *cmd, const char *mode) {
    (void)mode;
    if (strstr(cmd, "NAME,TYPE")) return answer("Home:802-11-wireless\n");
    if (strstr(cmd, "key-mgmt")) return answer(key_mgmt);
    return answer("password-1\n");
}

static ewifi_security_t read_as(const char *value) {
    ewifi_saved_cred_t cred[1];
    key_mgmt = value;
    return ewifi_extract_saved_passwords(cred, 1) == 1 ? cred[0].security : EWIFI_SEC_COUNT;
}

int main(void) {
    TEST_SUITE("eWiFi saved security, Linux");
    ASSERT_EQ(read_as("wpa-psk\n"), EWIFI_SEC_WPA2_PSK, "wpa-psk");
    ASSERT_EQ(read_as("sae\n"), EWIFI_SEC_WPA3_SAE, "sae");
    ASSERT_EQ(read_as("wpa-eap\n"), EWIFI_SEC_WPA2_ENT, "wpa-eap");
    ASSERT_EQ(read_as("wpa-eap-suite-b-192\n"), EWIFI_SEC_WPA3_ENT, "wpa-eap-suite-b-192");
    ASSERT_EQ(read_as("none\n"), EWIFI_SEC_WEP, "none is WEP");
    ASSERT_EQ(read_as("ieee8021x\n"), EWIFI_SEC_WEP, "ieee8021x is dynamic WEP");
    ASSERT_EQ(read_as("\n"), EWIFI_SEC_OPEN, "no key-mgmt is open");
    TEST_EXIT();
}
