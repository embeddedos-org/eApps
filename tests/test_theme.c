// SPDX-License-Identifier: MIT
// core/ui theme: light/dark state, palette selection, and that each palette's
// text colours can be read on the backgrounds they are drawn on.
#include "eapps_test.h"
#include "eapps/theme.h"

#include <stdbool.h>
#include <stdint.h>

/* WCAG 2.x relative luminance of a 0xRRGGBB colour. */
static double channel(uint32_t c8) {
    double c = (double)c8 / 255.0;
    return c <= 0.04045 ? c / 12.92 : pow((c + 0.055) / 1.055, 2.4);
}

static double luminance(uint32_t rgb) {
    return 0.2126 * channel((rgb >> 16) & 0xFF) +
           0.7152 * channel((rgb >> 8) & 0xFF) +
           0.0722 * channel(rgb & 0xFF);
}

static double contrast(uint32_t a, uint32_t b) {
    double la = luminance(a), lb = luminance(b);
    if (la < lb) { double t = la; la = lb; lb = t; }
    return (la + 0.05) / (lb + 0.05);
}

static void test_contrast_math(void) {
    TEST_SUITE("contrast helper");
    ASSERT_FLOAT_EQ(contrast(0x000000, 0xFFFFFF), 21.0, 0.01, "black on white is 21:1");
    ASSERT_FLOAT_EQ(contrast(0x777777, 0x777777), 1.0, 0.001, "a colour on itself is 1:1");
    ASSERT_FLOAT_EQ(contrast(0x767676, 0xFFFFFF), 4.54, 0.01, "#767676 on white is 4.54:1");
}

static void test_state(void) {
    TEST_SUITE("light/dark state");
    eapps_theme_init(false);
    ASSERT_FALSE(eapps_theme_is_dark(), "init(false) is light");
    const eapps_palette_t *light = eapps_theme_get_palette();
    ASSERT_NOT_NULL_RETURN(light, "light palette");

    eapps_theme_toggle();
    ASSERT_TRUE(eapps_theme_is_dark(), "toggle from light gives dark");
    const eapps_palette_t *dark = eapps_theme_get_palette();
    ASSERT_NOT_NULL_RETURN(dark, "dark palette");
    ASSERT_TRUE(light != dark, "light and dark are different palettes");
    ASSERT_TRUE(luminance(dark->background) < luminance(light->background),
                "the dark background is darker than the light one");

    eapps_theme_toggle();
    ASSERT_FALSE(eapps_theme_is_dark(), "a second toggle returns to light");
    ASSERT_TRUE(eapps_theme_get_palette() == light, "and to the light palette");

    eapps_theme_init(true);
    ASSERT_TRUE(eapps_theme_is_dark(), "init(true) is dark");
    ASSERT_TRUE(eapps_theme_get_palette() == dark, "init(true) selects the dark palette");
    eapps_theme_init(true);
    ASSERT_TRUE(eapps_theme_is_dark(), "init(true) twice stays dark (init sets, it does not toggle)");
    eapps_theme_init(false);
    ASSERT_TRUE(eapps_theme_get_palette() == light, "init(false) after dark selects light again");
}

static void check_palette(const char *name, const eapps_palette_t *p) {
    char msg[128];
    const uint32_t *all = (const uint32_t *)p;
    for (size_t i = 0; i < sizeof(*p) / sizeof(uint32_t); i++) {
        snprintf(msg, sizeof(msg), "%s: colour %u fits in 0xRRGGBB", name, (unsigned)i);
        ASSERT_TRUE(all[i] <= 0xFFFFFFu, msg);
    }
    /* 4.5:1 is the WCAG AA minimum for body text. */
    snprintf(msg, sizeof(msg), "%s: on_primary on primary >= 4.5:1", name);
    ASSERT_GTE(contrast(p->on_primary, p->primary), 4.5, msg);
    snprintf(msg, sizeof(msg), "%s: on_surface on surface >= 4.5:1", name);
    ASSERT_GTE(contrast(p->on_surface, p->surface), 4.5, msg);
    snprintf(msg, sizeof(msg), "%s: on_surface on background >= 4.5:1", name);
    ASSERT_GTE(contrast(p->on_surface, p->background), 4.5, msg);
    snprintf(msg, sizeof(msg), "%s: on_surface on card >= 4.5:1", name);
    ASSERT_GTE(contrast(p->on_surface, p->card), 4.5, msg);
    /* 3:1 is the WCAG AA minimum for status colours used as UI marks. */
    snprintf(msg, sizeof(msg), "%s: error on surface >= 3:1", name);
    ASSERT_GTE(contrast(p->error, p->surface), 3.0, msg);
    snprintf(msg, sizeof(msg), "%s: success on surface >= 3:1", name);
    ASSERT_GTE(contrast(p->success, p->surface), 3.0, msg);
    snprintf(msg, sizeof(msg), "%s: error and success differ", name);
    ASSERT_NEQ(p->error, p->success, msg);
}

static void test_palettes(void) {
    TEST_SUITE("palette readability");
    eapps_theme_init(false);
    check_palette("light", eapps_theme_get_palette());
    eapps_theme_init(true);
    check_palette("dark", eapps_theme_get_palette());
}

int main(void) {
    test_contrast_math();
    test_state();
    test_palettes();
    TEST_EXIT();
}
