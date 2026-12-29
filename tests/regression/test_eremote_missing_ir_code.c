// SPDX-License-Identifier: MIT
// eRemote engine: a missing IR code is not a missing transport.
#include "eapps_test.h"
// Included, not linked, so this builds in every category configuration.
#include "../../apps/eremote/eremote_engine.c"

int main(void) {
    static eremote_device_t ac;
    char fb[160];
    eremote_ir_db_init();
    strcpy(ac.brand, "Daikin");
    ac.type = EREMOTE_DEV_AC;

    TEST_SUITE("eRemote missing IR code");
    ac.conn = EREMOTE_CONN_IR;
    eremote_dispatch_cmd(&ac, CMD_TEMP_UP, fb, sizeof(fb));
    ASSERT_STR_EQ(fb, "[Direct/IR] No IR code for cmd=6", "IR on, no code in the database");
    ac.conn = 0;
    eremote_dispatch_cmd(&ac, CMD_TEMP_UP, fb, sizeof(fb));
    ASSERT_STR_EQ(fb, "[Direct] No transport cmd=6", "every transport off");
    ac.conn = EREMOTE_CONN_IR | EREMOTE_CONN_BLE;
    eremote_dispatch_cmd(&ac, CMD_TEMP_UP, fb, sizeof(fb));
    ASSERT_NOT_NULL(strstr(fb, "BLE GATT"), "BLE is still used when it is on");
    TEST_EXIT();
}
