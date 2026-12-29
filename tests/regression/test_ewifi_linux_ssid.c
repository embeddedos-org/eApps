// SPDX-License-Identifier: MIT
// eWiFi (Linux): a saved network must have its SSID, not its connection name.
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

static const char *ssid_answer;

static FILE *fake_popen(const char *cmd, const char *mode) {
    (void)mode;
    if (strstr(cmd, "NAME,TYPE")) return answer("Home (upstairs):802-11-wireless\n");
    if (!strstr(cmd, "'Home (upstairs)'")) return answer("");
    if (strstr(cmd, "802-11-wireless.ssid")) return answer(ssid_answer);
    if (strstr(cmd, ".psk")) return answer("password-1\n");
    return answer("wpa-psk\n");
}

int main(void) {
    ewifi_saved_cred_t cred[1];
    TEST_SUITE("eWiFi SSID of a saved network, Linux");
    ssid_answer = "HomeNetwork\n";
    ASSERT_EQ(ewifi_extract_saved_passwords(cred, 1), 1, "one saved network");
    ASSERT_STR_EQ(cred[0].ssid, "HomeNetwork", "the SSID is returned");
    ASSERT_STR_EQ(cred[0].password, "password-1", "the password is read by connection name");
    ssid_answer = "12345678901234567890123456789012\n";
    ewifi_extract_saved_passwords(cred, 1);
    ASSERT_EQ(strlen(cred[0].ssid), 32, "a 32-byte SSID is kept");
    ssid_answer = "";
    ewifi_extract_saved_passwords(cred, 1);
    ASSERT_STR_EQ(cred[0].ssid, "Home (upstairs)", "the name is used when nmcli gives no SSID");
    TEST_EXIT();
}
