// SPDX-License-Identifier: MIT
// eWiFi: the speed switch must skip networks that are not in the vault.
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
    TEST_SUITE("eWiFi speed switch, known networks only");
    start();
    ac.speed_auto_switch = true;
    ewifi_vault_add(&vault, "HomeNetwork", "password-1", NULL, true);
    ASSERT_TRUE(ewifi_switch_to_fastest(&ac, &vault), "a known network is joined");
    ASSERT_STR_EQ(ac.connected_ssid, "HomeNetwork", "it is the one in the vault");
    ASSERT_EQ(calls, 2, "one disconnect and one connect");

    start();
    ac.speed_auto_switch = true;
    ASSERT_FALSE(ewifi_switch_to_fastest(&ac, &vault), "nothing known: no switch");
    ASSERT_FALSE(ewifi_switch_to_fastest(&ac, NULL), "no vault: no switch");
    ASSERT_EQ(calls, 0, "the current link is not dropped");
    TEST_EXIT();
}
