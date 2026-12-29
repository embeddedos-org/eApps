// SPDX-License-Identifier: MIT
// Every character an app puts in a label must exist in that label's font. LVGL's
// built-in fonts hold ASCII, U+00B0, U+2022 and the LV_SYMBOL_* icons; any other
// character is drawn as an empty box.
#include "eapps_test.h"
#include "headless_lvgl.h"

// Included, not linked, so this builds in every category configuration. Each app
// has its own static "ctx".
#define ctx dice_ctx
#include "../../apps/dice/dice.c"
#undef ctx
#define ctx minesweeper_ctx
#include "../../apps/minesweeper/minesweeper.c"
#undef ctx
#define ctx ebirds_ctx
#include "../../apps/ebirds/ebirds.c"
#undef ctx
#define ctx eblocks_ctx
#include "../../apps/eblocks/eblocks.c"
#undef ctx
#define ctx ebuffer_ctx
#include "../../apps/ebuffer/ebuffer.c"
#undef ctx
#define ctx echess_ctx
#include "../../apps/echess/echess.c"
#undef ctx
#define ctx ecleaner_ctx
#include "../../apps/ecleaner/ecleaner.c"
#undef ctx
#define ctx econverter_ctx
#include "../../apps/econverter/econverter.c"
#undef ctx
#define ctx ecrush_ctx
#include "../../apps/ecrush/ecrush.c"
#undef ctx
#define ctx efiles_ctx
#include "../../apps/efiles/efiles.c"
#undef ctx
#define ctx ehmi_ctx
#include "../../apps/ehmi/ehmi.c"
#undef ctx
#define ctx epdf_ctx
#include "../../apps/epdf/epdf.c"
#undef ctx
#define ctx erunner_ctx
#include "../../apps/erunner/erunner.c"
#undef ctx
#define ctx esession_ctx
#include "../../apps/esession/esession.c"
#undef ctx
#define ctx esettings_ctx
#include "../../apps/esettings/esettings.c"
#undef ctx
#define ctx eslice_ctx
#include "../../apps/eslice/eslice.c"
#undef ctx
#define ctx esurfer_ctx
#include "../../apps/esurfer/esurfer.c"
#undef ctx
#define ctx etools_ctx
#include "../../apps/etools/etools.c"
#undef ctx
#define ctx eviewer_ctx
#include "../../apps/eviewer/eviewer.c"
#undef ctx
#define ctx evirustower_ctx
#include "../../apps/evirustower/evirustower.c"
#undef ctx
#define ctx evpn_ctx
#include "../../apps/evpn/evpn.c"
#undef ctx
#define ctx ezip_ctx
#include "../../apps/ezip/ezip.c"
#undef ctx
#define ctx suite_ctx
#include "../../apps/suite/suite.c"
#undef ctx
#define s_root etrack_root
#include "../../apps/etrack/etrack.c"
#undef s_root
// winsock2.h (ebot.c) must come before windows.h (ewifi_passwords.c).
#define ctx ebot_app_ctx
#include "../../apps/ebot/ebot.c"
#undef ctx
#define ctx ewifi_app_ctx
#include "../../apps/ewifi/ewifi.c"
#include "../../apps/ewifi/ewifi_engine.c"
#include "../../apps/ewifi/ewifi_passwords.c"
#include "../../apps/ewifi/ewifi_shellsafe.c"
#undef SCPY
#include "../../apps/ewifi/ewifi_vault.c"
#undef ctx

/* Decode one UTF-8 character and move *p past it. */
static uint32_t next_char(const char **p) {
    const unsigned char *s = (const unsigned char *)*p;
    int extra = s[0] >= 0xF0 ? 3 : s[0] >= 0xE0 ? 2 : s[0] >= 0xC0 ? 1 : 0;
    uint32_t c = extra == 0 ? s[0] : s[0] & (0x3Fu >> extra);
    for (int i = 1; i <= extra; i++) c = (c << 6) | (s[i] & 0x3F);
    *p += extra + 1;
    return c;
}

static uint32_t first_missing(lv_obj_t *obj) {
    if (lv_obj_check_type(obj, &lv_label_class)) {
        const lv_font_t *font = lv_obj_get_style_text_font(obj, LV_PART_MAIN);
        const char *p = lv_label_get_text(obj);
        while (*p) {
            uint32_t c = next_char(&p);
            lv_font_glyph_dsc_t dsc;
            if (c != '\n' && !lv_font_get_glyph_dsc(font, &dsc, c, 0)) return c;
        }
    }
    for (uint32_t i = 0; i < lv_obj_get_child_count(obj); i++) {
        uint32_t c = first_missing(lv_obj_get_child(obj, (int32_t)i));
        if (c) return c;
    }
    return 0;
}

static void check(const eapps_app_info_t *info, const eapps_app_lifecycle_t *lc) {
    lv_obj_t *page = lv_obj_create(lv_screen_active());
    char msg[96];
    lc->init(page);
    uint32_t c = first_missing(page);
    snprintf(msg, sizeof(msg), "%s: the font has every character (missing: U+%04X)",
             info->id, (unsigned)c);
    ASSERT_TRUE(lv_obj_get_child_count(page) > 0 && c == 0, msg);
    lc->deinit();
    lv_obj_delete(page);
}

int main(void) {
    hl_start();
    TEST_SUITE("Native app labels");
    check(&dice_info, &dice_lifecycle);
    check(&minesweeper_info, &minesweeper_lifecycle);
    check(&ebirds_info, &ebirds_lifecycle);
    check(&eblocks_info, &eblocks_lifecycle);
    check(&ebot_info, &ebot_lifecycle);
    check(&ebuffer_info, &ebuffer_lifecycle);
    check(&echess_info, &echess_lifecycle);
    check(&ecleaner_info, &ecleaner_lifecycle);
    check(&econverter_info, &econverter_lifecycle);
    check(&ecrush_info, &ecrush_lifecycle);
    check(&efiles_info, &efiles_lifecycle);
    check(&ehmi_info, &ehmi_lifecycle);
    check(&epdf_info, &epdf_lifecycle);
    check(&erunner_info, &erunner_lifecycle);
    check(&esession_info, &esession_lifecycle);
    check(&esettings_info, &esettings_lifecycle);
    check(&eslice_info, &eslice_lifecycle);
    check(&esurfer_info, &esurfer_lifecycle);
    check(&etools_info, &etools_lifecycle);
    check(&eviewer_info, &eviewer_lifecycle);
    check(&evirustower_info, &evirustower_lifecycle);
    check(&evpn_info, &evpn_lifecycle);
    check(&ezip_info, &ezip_lifecycle);
    check(&suite_info, &suite_lifecycle);
    check(&ewifi_info, &ewifi_lifecycle);
    check(&etrack_info, &etrack_lifecycle);
    for (st_t st = S_PEND; st <= S_FAIL; st++) {
        s_items[0].st = st;
        check(&etrack_info, &etrack_lifecycle);
    }
    TEST_EXIT();
}
