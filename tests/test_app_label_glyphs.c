// SPDX-License-Identifier: MIT
// Every character an app puts in a label must exist in that label's font.
// LVGL's built-in Montserrat fonts only hold ASCII, U+00B0, U+2022 and the
// LV_SYMBOL_* icons; any other character is drawn as an empty box.
// Each app is started on a headless display and its labels are checked.
#include "eapps_test.h"
#include "lvgl.h"
#include "eapps_core.h"

#define HL_W 480
#define HL_H 320

static uint8_t hl_buf[HL_W * 40 * 4];

static void hl_flush_cb(lv_display_t *d, const lv_area_t *a, uint8_t *px) {
    (void)a; (void)px;
    lv_display_flush_ready(d);
}

/* Decode one UTF-8 character starting at *i and advance *i past it. */
static uint32_t utf8_next(const char *s, size_t *i) {
    const unsigned char *p = (const unsigned char *)s + *i;
    if (p[0] < 0x80) { *i += 1; return p[0]; }
    if ((p[0] & 0xE0) == 0xC0 && p[1]) {
        *i += 2; return ((uint32_t)(p[0] & 0x1F) << 6) | (p[1] & 0x3F);
    }
    if ((p[0] & 0xF0) == 0xE0 && p[1] && p[2]) {
        *i += 3;
        return ((uint32_t)(p[0] & 0x0F) << 12) | ((uint32_t)(p[1] & 0x3F) << 6) | (p[2] & 0x3F);
    }
    if ((p[0] & 0xF8) == 0xF0 && p[1] && p[2] && p[3]) {
        *i += 4;
        return ((uint32_t)(p[0] & 0x07) << 18) | ((uint32_t)(p[1] & 0x3F) << 12) |
               ((uint32_t)(p[2] & 0x3F) << 6) | (p[3] & 0x3F);
    }
    *i += 1;
    return 0xFFFD;
}

static int missing_glyphs(lv_obj_t *obj, char *first_bad, size_t first_bad_len) {
    int missing = 0;
    if (lv_obj_check_type(obj, &lv_label_class)) {
        const char *txt = lv_label_get_text(obj);
        const lv_font_t *font = lv_obj_get_style_text_font(obj, LV_PART_MAIN);
        size_t i = 0;
        while (txt && txt[i]) {
            uint32_t cp = utf8_next(txt, &i);
            if (cp == '\n') continue;
            lv_font_glyph_dsc_t dsc;
            if (!lv_font_get_glyph_dsc(font, &dsc, cp, 0)) {
                if (missing == 0)
                    snprintf(first_bad, first_bad_len, "U+%04X in \"%s\"", (unsigned)cp, txt);
                missing++;
            }
        }
    }
    uint32_t n = lv_obj_get_child_count(obj);
    for (uint32_t c = 0; c < n; c++) {
        char tmp[128];
        int m = missing_glyphs(lv_obj_get_child(obj, (int32_t)c), tmp, sizeof(tmp));
        if (m && missing == 0) snprintf(first_bad, first_bad_len, "%s", tmp);
        missing += m;
    }
    return missing;
}

static lv_obj_t *base_scr;

static void check_app(const eapps_app_info_t *info, const eapps_app_lifecycle_t *lc) {
    lv_obj_t *scr = lv_obj_create(NULL);
    lv_screen_load(scr);
    ASSERT_TRUE(lc->init(scr), info->id);
    char bad[128] = "";
    int missing = missing_glyphs(scr, bad, sizeof(bad));
    char msg[256];
    snprintf(msg, sizeof(msg), "%s: every label character is in its font (first missing: %s)",
             info->id, missing ? bad : "none");
    ASSERT_EQ(missing, 0, msg);
    lc->deinit();
    lv_screen_load(base_scr);
    lv_obj_delete(scr);
}

#define CHECK_APP_GLYPHS(app) do { \
    extern const eapps_app_info_t app##_info; \
    extern const eapps_app_lifecycle_t app##_lifecycle; \
    check_app(&app##_info, &app##_lifecycle); \
} while (0)

int main(void) {
    lv_init();
    lv_display_t *disp = lv_display_create(HL_W, HL_H);
    lv_display_set_flush_cb(disp, hl_flush_cb);
    lv_display_set_buffers(disp, hl_buf, NULL, sizeof(hl_buf), LV_DISPLAY_RENDER_MODE_PARTIAL);
    base_scr = lv_screen_active();

    TEST_SUITE("App label glyphs");
#ifdef EAPPS_BUILD_MEDIA
    CHECK_APP_GLYPHS(emusic);
    CHECK_APP_GLYPHS(evideo);
    CHECK_APP_GLYPHS(egallery);
    CHECK_APP_GLYPHS(eplay);
    CHECK_APP_GLYPHS(epaint);
#endif
#ifdef EAPPS_BUILD_CONNECTIVITY
    CHECK_APP_GLYPHS(eftp);
    CHECK_APP_GLYPHS(eserial);
    CHECK_APP_GLYPHS(essh);
    CHECK_APP_GLYPHS(evnc);
    CHECK_APP_GLYPHS(etunnel);
    CHECK_APP_GLYPHS(echat);
#endif
#ifdef EAPPS_BUILD_WEB
    CHECK_APP_GLYPHS(eweb);
#endif
    TEST_EXIT();
}
