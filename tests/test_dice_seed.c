// SPDX-License-Identifier: MIT
// Dice Roller (native): the rolls are seeded from the clock, so two launches
// at different times do not roll the same sequence.
#include "eapps_test.h"
#include "lv_headless.h"
#include "dice.c"

#define ROLLS 8

static void launch_and_roll(lv_obj_t *scr, uint32_t tick, int out[ROLLS]) {
    lvh_tick = tick; /* LVGL's clock at launch */
    lv_obj_clean(scr);
    ASSERT_TRUE(dice_lifecycle.init(scr), "init succeeds");
    ASSERT_TRUE(ctx.seed != 0, "seed is nonzero");
    lv_obj_t *roll_btn = lv_obj_get_child(scr, 0);
    for (int i = 0; i < ROLLS; i++) lv_obj_send_event(roll_btn, LV_EVENT_CLICKED, NULL);
    ASSERT_EQ(ctx.hist_len, ROLLS, "every click rolled");
    memcpy(out, ctx.history, sizeof(int) * ROLLS);
}

int main(void) {
    lv_obj_t *scr = lvh_setup();
    TEST_SUITE("dice seed");

    int first[ROLLS], second[ROLLS];
    launch_and_roll(scr, 1000, first);
    launch_and_roll(scr, 2000, second);
    ASSERT_TRUE(memcmp(first, second, sizeof(first)) != 0,
                "launches at different times roll different sequences");

    dice_lifecycle.deinit();
    TEST_EXIT();
}
