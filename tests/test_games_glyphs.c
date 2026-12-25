// SPDX-License-Identifier: MIT
// Native game apps: every character in their labels has a glyph in the label's
// font. LVGL's built-in Montserrat fonts carry only ASCII 0x20-0x7E, U+00B0,
// U+2022 and the LV_SYMBOL_* icons; any other character is drawn as an empty
// placeholder box. Each app is started on a headless LVGL display and its
// labels are checked with lv_font_get_glyph_dsc().
#include "eapps_test.h"
#include "lvgl.h"
#include "eapps_core.h"

extern const eapps_app_lifecycle_t snake_lifecycle, tetris_lifecycle,
    minesweeper_lifecycle, dice_lifecycle, erunner_lifecycle, esurfer_lifecycle,
    echess_lifecycle, ebirds_lifecycle, eslice_lifecycle, eblocks_lifecycle,
    ecrush_lifecycle;

static uint8_t fb[480 * 320 * 2];

static void flush_cb(lv_display_t *d, const lv_area_t *a, uint8_t *px) {
    (void)a; (void)px;
    lv_display_flush_ready(d);
}

/* Decode one UTF-8 character at s[*i] and advance *i past it. */
static uint32_t utf8_next(const char *s, size_t *i) {
    const unsigned char *u = (const unsigned char *)s + *i;
    if (u[0] < 0x80) { *i += 1; return u[0]; }
    if ((u[0] & 0xE0) == 0xC0) { *i += 2; return ((u[0] & 0x1Fu) << 6) | (u[1] & 0x3Fu); }
    if ((u[0] & 0xF0) == 0xE0) {
        *i += 3;
        return ((u[0] & 0x0Fu) << 12) | ((u[1] & 0x3Fu) << 6) | (u[2] & 0x3Fu);
    }
    *i += 4;
    return ((u[0] & 0x07u) << 18) | ((u[1] & 0x3Fu) << 12) | ((u[2] & 0x3Fu) << 6) | (u[3] & 0x3Fu);
}

/* Count the characters of every label under obj that its font cannot draw. */
static int missing_glyphs(lv_obj_t *obj, const char *app) {
    int missing = 0;
    if (lv_obj_check_type(obj, &lv_label_class)) {
        const char *txt = lv_label_get_text(obj);
        const lv_font_t *font = lv_obj_get_style_text_font(obj, LV_PART_MAIN);
        for (size_t i = 0; txt[i];) {
            uint32_t cp = utf8_next(txt, &i);
            if (cp == '\n') continue;
            lv_font_glyph_dsc_t dsc;
            memset(&dsc, 0, sizeof(dsc));
            if (!lv_font_get_glyph_dsc(font, &dsc, cp, 0) || dsc.is_placeholder) {
                fprintf(stderr, "  %s: U+%04X has no glyph in label \"%s\"\n",
                        app, (unsigned)cp, txt);
                missing++;
            }
        }
    }
    for (uint32_t c = 0; c < lv_obj_get_child_count(obj); c++)
        missing += missing_glyphs(lv_obj_get_child(obj, (int32_t)c), app);
    return missing;
}

static void check_app(const char *name, const eapps_app_lifecycle_t *lc) {
    lv_obj_t *parent = lv_obj_create(lv_screen_active());
    ASSERT_TRUE(lc->init(parent), name);
    char msg[96];
    snprintf(msg, sizeof(msg), "%s: every label character has a glyph", name);
    int missing = missing_glyphs(parent, name);
    ASSERT_EQ(missing, 0, msg);
    lc->deinit();
    lv_obj_delete(parent);
}

int main(void) {
    lv_init();
    lv_display_t *disp = lv_display_create(480, 320);
    lv_display_set_flush_cb(disp, flush_cb);
    lv_display_set_buffers(disp, fb, NULL, sizeof(fb), LV_DISPLAY_RENDER_MODE_PARTIAL);

    TEST_SUITE("Native games - label glyphs");
    check_app("snake", &snake_lifecycle);
    check_app("tetris", &tetris_lifecycle);
    check_app("minesweeper", &minesweeper_lifecycle);
    check_app("dice", &dice_lifecycle);
    check_app("erunner", &erunner_lifecycle);
    check_app("esurfer", &esurfer_lifecycle);
    check_app("echess", &echess_lifecycle);
    check_app("ebirds", &ebirds_lifecycle);
    check_app("eslice", &eslice_lifecycle);
    check_app("eblocks", &eblocks_lifecycle);
    check_app("ecrush", &ecrush_lifecycle);
    TEST_EXIT();
}
