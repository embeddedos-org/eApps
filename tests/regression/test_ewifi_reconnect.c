// SPDX-License-Identifier: MIT
// eWiFi: reconnect must not drop the link when it cannot connect again.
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
    TEST_SUITE("eWiFi reconnect");
    start();
    ewifi_vault_add(&vault, "HomeNetwork", "password-1", NULL, true);
    ASSERT_FALSE(ewifi_ac_reconnect(&ac, &vault), "auto-connect off: refused");
    ASSERT_EQ(calls, 0, "auto-connect off: the link is kept");
    ASSERT_EQ(ac.state, EWIFI_AC_DISABLED, "auto-connect off: the state is kept");

    ewifi_ac_enable(&ac, true);
    ASSERT_FALSE(ewifi_ac_reconnect(&ac, NULL), "no vault: refused");
    ewifi_vault_set_pin(&vault, "1234");
    ewifi_vault_lock(&vault);
    ASSERT_FALSE(ewifi_ac_reconnect(&ac, &vault), "locked vault: refused");
    ASSERT_EQ(calls, 0, "no vault or a locked one: the link is kept");

    ewifi_vault_unlock(&vault, "1234");
    ASSERT_TRUE(ewifi_ac_reconnect(&ac, &vault), "unlocked and enabled: reconnected");
    ASSERT_NOT_NULL(strstr(last_cmd, "HomeNetwork"), "the last command joins the network");
    TEST_EXIT();
}
