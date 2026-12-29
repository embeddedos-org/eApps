// SPDX-License-Identifier: MIT
// eWiFi: after leaving a network, the speed switch must join it again before it
// says that it is connected to it.
#include "eapps_test.h"
// Every system() call in the vault is recorded here, so no test touches the
// Wi-Fi of the machine. The sources are included for that, and to build in every
// category configuration.
#include "../../apps/ewifi/ewifi_engine.c"
#include "../../apps/ewifi/ewifi_passwords.c"
#include "../../apps/ewifi/ewifi_shellsafe.c"
#undef SCPY

static int calls;
static char last_cmd[512];
static const char *refuse;

static int fake_system(const char *cmd) {
    calls++;
    snprintf(last_cmd, sizeof(last_cmd), "%s", cmd);
    return refuse && strstr(cmd, refuse) ? 1 : 0;
}
#define system fake_system
#include "../../apps/ewifi/ewifi_vault.c"
#undef system

static ewifi_auto_connect_t ac;
static ewifi_vault_t vault;

static void start(void) {
    calls = 0;
    refuse = NULL;
    ewifi_engine_init();
    ewifi_ac_init(&ac);
    ewifi_vault_init(&vault);
}

int main(void) {
    TEST_SUITE("eWiFi speed switch, fastest network refuses");
    start();
    ewifi_vault_add(&vault, "WiFi7_Ultra", "password-1", NULL, true);
    ewifi_vault_add(&vault, "HomeNetwork_5G", "password-2", NULL, true);
    ac.speed_auto_switch = true;
    ac.state = EWIFI_AC_CONNECTED;
    strcpy(ac.connected_ssid, "HomeNetwork_5G");
    refuse = "WiFi7_Ultra";
    bool ok = ewifi_switch_to_fastest(&ac, &vault);
    ASSERT_TRUE(ok, "the switch succeeds on the next network");
    ASSERT_NOT_NULL(strstr(last_cmd, "HomeNetwork_5G"), "the old network is joined again");
    ASSERT_EQ(ac.state, EWIFI_AC_CONNECTED, "the state is Connected");
    ASSERT_STR_EQ(ac.connected_ssid, "HomeNetwork_5G", "the old network is reported");

    TEST_SUITE("eWiFi speed switch, every network refuses");
    refuse = " ";
    ASSERT_FALSE(ewifi_switch_to_fastest(&ac, &vault) && ac.state != EWIFI_AC_CONNECTED,
                 "success is not reported without a connection");

    TEST_SUITE("eWiFi speed switch, already on the fastest");
    start();
    ewifi_vault_add(&vault, "WiFi7_Ultra", "password-1", NULL, true);
    ac.speed_auto_switch = true;
    ac.state = EWIFI_AC_CONNECTED;
    strcpy(ac.connected_ssid, "WiFi7_Ultra");
    ASSERT_TRUE(ewifi_switch_to_fastest(&ac, &vault), "success");
    ASSERT_EQ(calls, 0, "no command is run");
    TEST_EXIT();
}
