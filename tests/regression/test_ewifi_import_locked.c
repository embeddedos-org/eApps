// SPDX-License-Identifier: MIT
// eWiFi vault: an import that stores nothing must not report success.
#include "eapps_test.h"
#include "../../apps/ewifi/ewifi_engine.c"
#include "../../apps/ewifi/ewifi_shellsafe.c"
#undef SCPY
#include "../../apps/ewifi/ewifi_vault.c"

/* Stands in for ewifi_passwords.c, so the machine's own passwords are not read. */
int ewifi_extract_saved_passwords(ewifi_saved_cred_t *out, int max) {
    (void)max;
    memset(out, 0, sizeof(*out));
    strcpy(out->ssid, "HomeNetwork");
    strcpy(out->password, "password-1");
    out->password_found = true;
    return 1;
}
bool ewifi_extract_password_for_ssid(const char *ssid, ewifi_saved_cred_t *out) {
    (void)ssid; (void)out;
    return false;
}

int main(void) {
    static ewifi_vault_t v;
    TEST_SUITE("eWiFi vault import");
    ewifi_vault_init(&v);
    ewifi_vault_set_pin(&v, "1234");
    ewifi_vault_lock(&v);
    ASSERT_FALSE(ewifi_vault_import_os(&v), "locked vault: nothing imported");
    ASSERT_EQ(v.count, 0, "locked vault: no entry");

    ewifi_vault_unlock(&v, "1234");
    ASSERT_TRUE(ewifi_vault_import_os(&v), "unlocked vault: imported");
    ASSERT_EQ(v.count, 1, "unlocked vault: one entry");
    ASSERT_FALSE(ewifi_vault_import_os(&v), "a second import adds nothing");

    ewifi_vault_init(&v);
    for (int i = 0; i < EWIFI_VAULT_MAX; i++) {
        char ssid[16];
        snprintf(ssid, sizeof(ssid), "net-%d", i);
        ewifi_vault_add(&v, ssid, "password-1", NULL, true);
    }
    ASSERT_FALSE(ewifi_vault_import_os(&v), "full vault: nothing imported");
    TEST_EXIT();
}
