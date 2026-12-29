// SPDX-License-Identifier: MIT
// eWiFi (Linux): disconnect must use the Wi-Fi interface of the machine.
#include "eapps_test.h"
#include "../../apps/ewifi/ewifi.h"
#include "../../apps/ewifi/ewifi_shellsafe.c"

/* popen() answers from here, so no command runs and the machine's own passwords
 * are not read. The Linux branch is compiled on every platform. */
static FILE *fake_popen(const char *cmd, const char *mode);
static int fake_system(const char *cmd);
#undef _WIN32
#undef __APPLE__
#undef __linux__
#define __linux__ 1
#undef popen
#undef pclose
#define popen fake_popen
#define pclose fclose
#define system fake_system
#include "../../apps/ewifi/ewifi_vault.c"
#undef popen
#undef pclose
#undef system
#include "../../apps/ewifi/ewifi_engine.c"

static FILE *answer(const char *text) {
    FILE *f = tmpfile();
    if (f) { fputs(text, f); rewind(f); }
    return f;
}

static const char *devices;
static char ran[160];

int ewifi_extract_saved_passwords(ewifi_saved_cred_t *out, int max) {
    (void)out; (void)max;
    return 0;
}
static FILE *fake_popen(const char *cmd, const char *mode) {
    (void)cmd; (void)mode;
    return answer(devices);
}
static int fake_system(const char *cmd) {
    snprintf(ran, sizeof(ran), "%s", cmd);
    return 0;
}
static bool disconnect_with(const char *list) {
    devices = list;
    ran[0] = '\0';
    return ewifi_ac_disconnect();
}

int main(void) {
    TEST_SUITE("eWiFi interface name, Linux");
    ASSERT_TRUE(disconnect_with("enp3s0:ethernet:connected\nwlp2s0:wifi:connected\n"
                                "p2p-dev-wlp2s0:wifi-p2p:disconnected\n"), "disconnected");
    ASSERT_STR_EQ(ran, "nmcli device disconnect 'wlp2s0' 2>/dev/null", "wlp2s0 is used");
    disconnect_with("wlan0:wifi:disconnected\nwlan1:wifi:connected\n");
    ASSERT_STR_EQ(ran, "nmcli device disconnect 'wlan1' 2>/dev/null", "the connected one is used");
    ASSERT_FALSE(disconnect_with("enp3s0:ethernet:connected\n"), "no Wi-Fi interface: false");
    ASSERT_STR_EQ(ran, "", "no Wi-Fi interface: no command");
    TEST_EXIT();
}
