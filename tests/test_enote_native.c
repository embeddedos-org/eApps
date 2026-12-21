// SPDX-License-Identifier: MIT
// eNote (native): the word count shown under the note (#200).
#include "eapps_test.h"
#include "lvgl_headless.h"
#include "enote.c"

static void expect_words(const char *what, const char *text, const char *expected) {
    lv_textarea_set_text(ctx.textarea, text);
    ASSERT_STR_EQ(lv_label_get_text(ctx.lbl_wordcount), expected, what);
}

int main(void) {
    TEST_SUITE("eNote native word count");
    lv_obj_t *scr = headless_setup();
    ASSERT_TRUE(enote_lifecycle.init(scr), "enote init");

    expect_words("empty", "", "Words: 0");
    expect_words("space", "one two", "Words: 2");
    expect_words("newline", "one\ntwo", "Words: 2");
    expect_words("tab", "one\ttwo", "Words: 2");
    expect_words("CRLF", "one\r\ntwo", "Words: 2");
    expect_words("vertical tab and form feed", "one\vtwo\fthree", "Words: 3");
    expect_words("whitespace only", " \t\n ", "Words: 0");
    expect_words("punctuation is not a separator", "one,two", "Words: 1");
    expect_words("UTF-8 letters", "caf\xc3\xa9 na\xc3\xafve", "Words: 2");

    enote_lifecycle.deinit();
    TEST_EXIT();
}
