// SPDX-License-Identifier: MIT
// eWiFi: a WPA key can be 64 hex digits. All of them must be kept.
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

#undef __linux__
#undef SCPY
#include "../../apps/ewifi/ewifi_engine.c"
#include "../../apps/ewifi/ewifi_vault.c"

#define KEY "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"

static FILE *fake_popen(const char *cmd, const char *mode) {
    (void)mode;
    if (strstr(cmd, "NAME,TYPE")) return answer("HexNet:802-11-wireless\n");
    if (strstr(cmd, ".psk")) return answer(KEY "\n");
    return answer("wpa-psk\n");
}

int main(void) {
    static ewifi_vault_t v;
    ewifi_saved_cred_t cred[2];
    TEST_SUITE("eWiFi 64-digit key");
    ASSERT_EQ(ewifi_extract_saved_passwords(cred, 2), 1, "one saved network");
    ASSERT_STR_EQ(cred[0].password, KEY, "the reader keeps 64 digits");
    ASSERT_TRUE(ewifi_extract_password_for_ssid("HexNet", &cred[1]), "found by name");
    ASSERT_STR_EQ(cred[1].password, KEY, "the reader by name keeps 64 digits");

    ewifi_vault_init(&v);
    ASSERT_TRUE(ewifi_vault_add(&v, "HexNet", KEY, NULL, true), "added to the vault");
    ASSERT_STR_EQ(ewifi_vault_get(&v, 0)->password, KEY, "the vault keeps 64 digits");
    ewifi_vault_set_pin(&v, "1234");
    ewifi_vault_lock(&v);
    ewifi_vault_unlock(&v, "1234");
    ASSERT_STR_EQ(ewifi_vault_get(&v, 0)->password, KEY, "also after lock and unlock");
    TEST_EXIT();
}
