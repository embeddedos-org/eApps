// SPDX-License-Identifier: MIT
// eWiFi (demo data): each entry must have the security type it names.
#include "eapps_test.h"
#include "../../apps/ewifi/ewifi.h"
#undef _WIN32
#undef __APPLE__
#undef __linux__
#include "../../apps/ewifi/ewifi_passwords.c"
#include "../../apps/ewifi/ewifi_engine.c"

int main(void) {
    ewifi_saved_cred_t cred[3];
    TEST_SUITE("eWiFi saved security, demo data");
    ASSERT_EQ(ewifi_extract_saved_passwords(cred, 3), 3, "three demo networks");
    for (int i = 0; i < 3; i++)
        ASSERT_STR_EQ(ewifi_security_str(cred[i].security), cred[i].auth_type, cred[i].ssid);
    TEST_EXIT();
}
