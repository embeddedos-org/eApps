// SPDX-License-Identifier: MIT
// eWiFi: auto-connect must stop after max_retries.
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
    TEST_SUITE("eWiFi auto-connect retries");
    start();
    ewifi_vault_add(&vault, "HomeNetwork", "password-1", NULL, true);
    ewifi_ac_enable(&ac, true);
    refuse = "HomeNetwork";
    for (int i = 0; i < 7; i++) ewifi_ac_tick(&ac, &vault);
    ASSERT_EQ(calls, 5, "five attempts, then no more");
    ASSERT_EQ(ac.retry_count, 5, "the counter stops at the limit");
    ASSERT_EQ(ac.state, EWIFI_AC_FAILED, "the state is Failed");

    refuse = NULL;
    ewifi_ac_enable(&ac, true);
    ASSERT_EQ(ewifi_ac_tick(&ac, &vault), EWIFI_AC_CONNECTED, "enabling again starts over");

    ac.state = EWIFI_AC_FAILED;
    ac.retry_count = ac.max_retries;
    ASSERT_TRUE(ewifi_ac_reconnect(&ac, &vault), "reconnect starts over too");
    TEST_EXIT();
}
