// SPDX-License-Identifier: MIT
// eWiFi: the risk label must match the score.
#include "eapps_test.h"
#include "headless_lvgl.h"
#include "stand_in_widgets.h"
// Included to reach the static tab builder and to build in every category
// configuration.
#include "../../apps/ewifi/ewifi.c"
#include "../../apps/ewifi/ewifi_engine.c"
#include "../../apps/ewifi/ewifi_passwords.c"
#include "../../apps/ewifi/ewifi_shellsafe.c"
#undef SCPY
#include "../../apps/ewifi/ewifi_vault.c"

static const char *risk_label(lv_obj_t *scr, ewifi_security_t sec, ewifi_standard_t std) {
    lv_obj_clean(scr);
    memset(&s_networks[0], 0, sizeof(s_networks[0]));
    s_networks[0].security = sec;
    s_networks[0].standard = std;
    s_net_count = 1;
    build_security_tab(scr);
    return lv_label_get_text(lv_obj_get_child(lv_obj_get_child(scr, 0), 1));
}

int main(void) {
    lv_obj_t *scr = hl_start();
    TEST_SUITE("eWiFi risk labels");
    ASSERT_STR_EQ(risk_label(scr, EWIFI_SEC_WPA3_SAE, EWIFI_STD_AX), "Risk Level: SECURE", "score 100");
    ASSERT_STR_EQ(risk_label(scr, EWIFI_SEC_WPA, EWIFI_STD_N), "Risk Level: LOW", "score 80");
    ASSERT_STR_EQ(risk_label(scr, EWIFI_SEC_WEP, EWIFI_STD_N), "Risk Level: MEDIUM", "score 60");
    ASSERT_STR_EQ(risk_label(scr, EWIFI_SEC_OPEN, EWIFI_STD_G), "Risk Level: HIGH", "score 40");
    TEST_EXIT();
}
