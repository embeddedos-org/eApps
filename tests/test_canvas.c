// SPDX-License-Identifier: MIT
// core/ui canvas: creation, and that every call is safe on a NULL handle and at
// the ends of the undo/redo range. The canvas is opaque (no getters), so these
// tests check what callers can rely on: no crash, no out-of-range state.
#include "eapps_test.h"
#include "eapps/canvas.h"

static void test_create(void) {
    TEST_SUITE("create and destroy");
    eapps_canvas_t *c = eapps_canvas_create(NULL, 320, 240);
    ASSERT_NOT_NULL_RETURN(c, "create with a NULL parent (headless) gives a canvas");
    eapps_canvas_t *d = eapps_canvas_create(NULL, 320, 240);
    ASSERT_NOT_NULL_RETURN(d, "a second canvas");
    ASSERT_TRUE(c != d, "each create gives its own canvas");
    eapps_canvas_destroy(d);
    eapps_canvas_destroy(c);
    eapps_canvas_destroy(NULL);
    ASSERT_TRUE(true, "destroy(NULL) is a no-op");
}

static void test_null_handle(void) {
    TEST_SUITE("NULL handle");
    eapps_canvas_set_tool(NULL, EAPPS_DRAW_RECT);
    eapps_canvas_set_color(NULL, 0xFF0000);
    eapps_canvas_set_width(NULL, 8);
    eapps_canvas_undo(NULL);
    eapps_canvas_redo(NULL);
    eapps_canvas_clear(NULL);
    ASSERT_TRUE(true, "every setter, undo, redo and clear accept NULL");
}

static void test_settings(void) {
    TEST_SUITE("tool, colour and width");
    eapps_canvas_t *c = eapps_canvas_create(NULL, 100, 100);
    ASSERT_NOT_NULL_RETURN(c, "create");
    for (int t = EAPPS_DRAW_PEN; t < EAPPS_DRAW_TOOL_COUNT; t++)
        eapps_canvas_set_tool(c, (eapps_draw_tool_t)t);
    eapps_canvas_set_color(c, 0x000000);
    eapps_canvas_set_color(c, 0xFFFFFF);
    eapps_canvas_set_width(c, 0);
    eapps_canvas_set_width(c, 255);
    ASSERT_EQ(EAPPS_DRAW_TOOL_COUNT, 5, "five drawing tools");
    eapps_canvas_destroy(c);
}

static void test_undo_redo_bounds(void) {
    TEST_SUITE("undo/redo at the ends of the history");
    eapps_canvas_t *c = eapps_canvas_create(NULL, 100, 100);
    ASSERT_NOT_NULL_RETURN(c, "create");
    /* An empty history: repeated undo and redo must stay in range. */
    for (int i = 0; i < 1000; i++) eapps_canvas_undo(c);
    for (int i = 0; i < 1000; i++) eapps_canvas_redo(c);
    for (int i = 0; i < 10; i++) { eapps_canvas_undo(c); eapps_canvas_redo(c); }
    eapps_canvas_clear(c);
    eapps_canvas_clear(c);
    eapps_canvas_undo(c);
    eapps_canvas_redo(c);
    ASSERT_TRUE(true, "undo, redo and clear on an empty history");
    eapps_canvas_destroy(c);
}

static void test_layout_limits(void) {
    TEST_SUITE("stroke limits");
    eapps_draw_stroke_t s;
    ASSERT_EQ((int)(sizeof(s.points) / sizeof(s.points[0])), EAPPS_CANVAS_MAX_POINTS,
              "a stroke holds EAPPS_CANVAS_MAX_POINTS points");
    ASSERT_TRUE(EAPPS_CANVAS_MAX_POINTS <= 32767 && EAPPS_CANVAS_MAX_STROKES > 0,
                "limits fit the int16 point coordinates and are non-zero");
}

int main(void) {
    test_create();
    test_null_handle();
    test_settings();
    test_undo_redo_bounds();
    test_layout_limits();
    TEST_EXIT();
}
