// SPDX-License-Identifier: MIT
// eRemote engine: a learned code must be sent for the command it was learned for.
#include "eapps_test.h"
// Included, not linked, so this builds in every category configuration.
#include "../../apps/eremote/eremote_engine.c"

int main(void) {
    static eremote_device_t ac;
    char fb[160];
    eremote_ir_db_init();
    strcpy(ac.brand, "Daikin");
    ac.type = EREMOTE_DEV_AC;
    ac.conn = EREMOTE_CONN_IR;

    TEST_SUITE("eRemote learned codes");
    eremote_learn_start(CMD_TEMP_UP);
    eremote_learn_simulate_capture();
    ASSERT_TRUE(eremote_learn_store(&ac), "the code is stored");
    eremote_dispatch_cmd(&ac, CMD_TEMP_UP, fb, sizeof(fb));
    ASSERT_STR_EQ(fb, "[Direct/IR] RAW 6 pulses @ 38000Hz", "the learned code is used");
    eremote_dispatch_cmd(&ac, CMD_TEMP_DOWN, fb, sizeof(fb));
    ASSERT_NULL(strstr(fb, "RAW"), "another command does not use it");

    eremote_dispatch_cmd(&ac, CMD_POWER, fb, sizeof(fb));
    ASSERT_NOT_NULL(strstr(fb, "NEC"), "a command that was not learned uses the database");
    eremote_learn_start(CMD_POWER);
    eremote_learn_simulate_capture();
    eremote_learn_store(&ac);
    eremote_dispatch_cmd(&ac, CMD_POWER, fb, sizeof(fb));
    ASSERT_NOT_NULL(strstr(fb, "RAW"), "a learned code wins over the database");

    ac.conn = EREMOTE_CONN_BLE;
    eremote_dispatch_cmd(&ac, CMD_TEMP_UP, fb, sizeof(fb));
    ASSERT_NOT_NULL(strstr(fb, "BLE GATT"), "with IR off the learned IR code is not used");
    TEST_EXIT();
}
