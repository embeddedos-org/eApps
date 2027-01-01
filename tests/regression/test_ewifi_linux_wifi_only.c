// SPDX-License-Identifier: MIT
// eWiFi (Linux): a wired connection must not be listed as a Wi-Fi network.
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

static FILE *fake_popen(const char *cmd, const char *mode) {
    (void)mode;
    if (strstr(cmd, "NAME,TYPE"))
        return answer("wireless-dock:802-3-ethernet\n"
                      "802-11-wireless:vpn\n"
                      "Home:802-11-wireless\n");
    return answer("");
}

int main(void) {
    ewifi_saved_cred_t cred[4];
    TEST_SUITE("eWiFi connection type, Linux");
    ASSERT_EQ(ewifi_extract_saved_passwords(cred, 4), 1, "only the Wi-Fi connection is listed");
    ASSERT_STR_EQ(cred[0].ssid, "Home", "it is Home");
    TEST_EXIT();
}
