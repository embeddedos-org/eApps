// SPDX-License-Identifier: MIT
// eWiFi (macOS): a saved network must have the security type of its profile.
#include "eapps_test.h"
#include "../../apps/ewifi/ewifi.h"
#include "../../apps/ewifi/ewifi_shellsafe.c"

/* popen() answers from here, so no command runs and the machine's own passwords
 * are not read. The macOS branch is compiled on every platform. */
static FILE *fake_popen(const char *cmd, const char *mode);
#undef _WIN32
#undef __APPLE__
#undef __linux__
#define __APPLE__ 1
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

static const char *key;

static FILE *fake_popen(const char *cmd, const char *mode) {
    (void)mode;
    return answer(strstr(cmd, "listpreferred") ? "Home\n" : key);
}

int main(void) {
    ewifi_saved_cred_t cred[1];
    TEST_SUITE("eWiFi saved security, macOS");
    key = "password-1\n";
    ASSERT_EQ(ewifi_extract_saved_passwords(cred, 1), 1, "one saved network");
    ASSERT_EQ(cred[0].security, EWIFI_SEC_WPA2_PSK, "a network with a password is WPA2");
    key = "";
    ewifi_extract_saved_passwords(cred, 1);
    ASSERT_EQ(cred[0].security, EWIFI_SEC_OPEN, "without a password nothing is claimed");
    TEST_EXIT();
}
