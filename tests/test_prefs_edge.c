// SPDX-License-Identifier: MIT
// Edge cases for core/storage prefs: NULL handling, the .ini format on disk,
// capacity limits, and keys or values that cannot be stored in key=value lines.
#include "eapps_test.h"
#include "eapps/prefs.h"

#include <limits.h>
#include <stdbool.h>

/* Every test uses its own app id, so its <id>.ini file never meets another's. */
static void write_file(const char *path, const char *text) {
    FILE *f = fopen(path, "wb");
    if (!f) return;
    fputs(text, f);
    fclose(f);
}

static int count_lines(const char *path) {
    FILE *f = fopen(path, "r");
    if (!f) return -1;
    int n = 0, ch;
    while ((ch = fgetc(f)) != EOF)
        if (ch == '\n') n++;
    fclose(f);
    return n;
}

static void test_null_handling(void) {
    TEST_SUITE("NULL handling");
    ASSERT_NULL(eapps_prefs_init(NULL), "init(NULL) returns NULL");
    ASSERT_STR_EQ(eapps_prefs_get_string(NULL, "k", "def"), "def", "get_string on NULL prefs gives the default");
    ASSERT_EQ(eapps_prefs_get_int(NULL, "k", 7), 7, "get_int on NULL prefs gives the default");
    ASSERT_TRUE(eapps_prefs_get_bool(NULL, "k", true), "get_bool on NULL prefs gives the default");
    ASSERT_FALSE(eapps_prefs_save(NULL), "save(NULL) fails");
    eapps_prefs_set_string(NULL, "k", "v");
    eapps_prefs_set_int(NULL, "k", 1);
    eapps_prefs_set_bool(NULL, "k", true);
    eapps_prefs_deinit(NULL);
    ASSERT_TRUE(true, "setters and deinit accept NULL prefs");

    remove("edge_null.ini");
    eapps_prefs_t *p = eapps_prefs_init("edge_null");
    ASSERT_NOT_NULL_RETURN(p, "init");
    ASSERT_STR_EQ(eapps_prefs_get_string(p, NULL, "def"), "def", "NULL key gives the default");
    eapps_prefs_set_string(p, NULL, "v");
    eapps_prefs_set_string(p, "k", NULL);
    ASSERT_STR_EQ(eapps_prefs_get_string(p, "k", "def"), "def", "NULL value is not stored");
    ASSERT_TRUE(eapps_prefs_save(p), "save");
    ASSERT_EQ(count_lines("edge_null.ini"), 0, "nothing written for NULL keys or values");
    eapps_prefs_deinit(p);
    remove("edge_null.ini");
}

static void test_values(void) {
    TEST_SUITE("values");
    remove("edge_values.ini");
    eapps_prefs_t *p = eapps_prefs_init("edge_values");
    ASSERT_NOT_NULL_RETURN(p, "init");

    eapps_prefs_set_string(p, "k", "one");
    eapps_prefs_set_string(p, "k", "two");
    ASSERT_STR_EQ(eapps_prefs_get_string(p, "k", ""), "two", "overwrite replaces the value");
    eapps_prefs_set_string(p, "empty", "");
    ASSERT_STR_EQ(eapps_prefs_get_string(p, "empty", "def"), "", "empty value is stored, not the default");
    eapps_prefs_set_string(p, "eq", "a=b=c");
    eapps_prefs_set_string(p, "utf8", "caf\xc3\xa9 \xe2\x82\xac");
    eapps_prefs_set_int(p, "neg", -42);
    eapps_prefs_set_int(p, "max", INT_MAX);
    eapps_prefs_set_int(p, "min", INT_MIN);
    eapps_prefs_set_bool(p, "on", true);
    eapps_prefs_set_bool(p, "off", false);
    ASSERT_TRUE(eapps_prefs_save(p), "save");
    ASSERT_EQ(count_lines("edge_values.ini"), 9, "an overwritten key is written once");
    eapps_prefs_deinit(p);

    p = eapps_prefs_init("edge_values");
    ASSERT_NOT_NULL_RETURN(p, "reload");
    ASSERT_STR_EQ(eapps_prefs_get_string(p, "k", ""), "two", "overwritten value persists");
    ASSERT_STR_EQ(eapps_prefs_get_string(p, "empty", "def"), "", "empty value persists");
    ASSERT_STR_EQ(eapps_prefs_get_string(p, "eq", ""), "a=b=c", "'=' inside a value persists");
    ASSERT_STR_EQ(eapps_prefs_get_string(p, "utf8", ""), "caf\xc3\xa9 \xe2\x82\xac", "UTF-8 value persists");
    ASSERT_EQ(eapps_prefs_get_int(p, "neg", 0), -42, "negative int persists");
    ASSERT_EQ(eapps_prefs_get_int(p, "max", 0), INT_MAX, "INT_MAX persists");
    ASSERT_EQ(eapps_prefs_get_int(p, "min", 0), INT_MIN, "INT_MIN persists");
    ASSERT_TRUE(eapps_prefs_get_bool(p, "on", false), "true persists");
    ASSERT_FALSE(eapps_prefs_get_bool(p, "off", true), "false persists");
    eapps_prefs_deinit(p);
    remove("edge_values.ini");
}

static void test_bool_parsing(void) {
    TEST_SUITE("bool parsing");
    remove("edge_bool.ini");
    eapps_prefs_t *p = eapps_prefs_init("edge_bool");
    ASSERT_NOT_NULL_RETURN(p, "init");
    eapps_prefs_set_string(p, "a", "1");
    eapps_prefs_set_string(p, "b", "0");
    eapps_prefs_set_string(p, "c", "yes");
    ASSERT_TRUE(eapps_prefs_get_bool(p, "a", false), "\"1\" reads as true");
    ASSERT_FALSE(eapps_prefs_get_bool(p, "b", true), "\"0\" reads as false");
    ASSERT_FALSE(eapps_prefs_get_bool(p, "c", true), "any other stored text reads as false, not the default");
    eapps_prefs_set_string(p, "n", "12abc");
    ASSERT_EQ(eapps_prefs_get_int(p, "n", 0), 12, "get_int reads the leading number");
    eapps_prefs_deinit(p);
    remove("edge_bool.ini");
}

static void test_file_format(void) {
    TEST_SUITE("reading the .ini file");
    write_file("edge_file.ini",
               "crlf=windows\r\n"
               "no equals sign here\r\n"
               "=nokey\n"
               "plain=unix\n"
               "last=no newline");
    eapps_prefs_t *p = eapps_prefs_init("edge_file");
    ASSERT_NOT_NULL_RETURN(p, "init");
    ASSERT_STR_EQ(eapps_prefs_get_string(p, "crlf", ""), "windows", "CRLF line ending is stripped");
    ASSERT_STR_EQ(eapps_prefs_get_string(p, "plain", ""), "unix", "LF line ending is stripped");
    ASSERT_STR_EQ(eapps_prefs_get_string(p, "last", ""), "no newline", "last line without newline is read");
    ASSERT_STR_EQ(eapps_prefs_get_string(p, "no equals sign here", "def"), "def", "line without '=' is skipped");
    eapps_prefs_deinit(p);
    remove("edge_file.ini");
}

static void test_capacity(void) {
    TEST_SUITE("capacity");
    remove("edge_cap.ini");
    eapps_prefs_t *p = eapps_prefs_init("edge_cap");
    ASSERT_NOT_NULL_RETURN(p, "init");
    char key[16];
    for (int i = 0; i < 64; i++) {
        snprintf(key, sizeof(key), "k%d", i);
        eapps_prefs_set_int(p, key, i);
    }
    eapps_prefs_set_int(p, "overflow", 1);
    ASSERT_EQ(eapps_prefs_get_int(p, "overflow", -1), -1, "the 65th key is not stored");
    eapps_prefs_set_int(p, "k0", 100);
    ASSERT_EQ(eapps_prefs_get_int(p, "k0", -1), 100, "a full table still updates existing keys");
    ASSERT_EQ(eapps_prefs_get_int(p, "k63", -1), 63, "the 64th key is kept");

    char longval[400];
    memset(longval, 'v', sizeof(longval) - 1);
    longval[sizeof(longval) - 1] = '\0';
    eapps_prefs_set_string(p, "k1", longval);
    ASSERT_EQ((int)strlen(eapps_prefs_get_string(p, "k1", "")), 255, "a long value is cut to 255 bytes");
    ASSERT_TRUE(eapps_prefs_save(p), "save");
    eapps_prefs_deinit(p);

    p = eapps_prefs_init("edge_cap");
    ASSERT_NOT_NULL_RETURN(p, "reload");
    ASSERT_EQ((int)strlen(eapps_prefs_get_string(p, "k1", "")), 255, "the cut value reloads whole");
    ASSERT_EQ(eapps_prefs_get_int(p, "k63", -1), 63, "all 64 keys reload");
    eapps_prefs_deinit(p);
    remove("edge_cap.ini");
}

/* Regression: a key longer than the 63-byte key buffer was stored cut short,
 * so it could never be found again and every set added another copy of it.
 * Repeating one such set filled the table, and normal keys were then lost. */
static void test_long_key(void) {
    TEST_SUITE("keys longer than the key buffer");
    remove("edge_longkey.ini");
    eapps_prefs_t *p = eapps_prefs_init("edge_longkey");
    ASSERT_NOT_NULL_RETURN(p, "init");
    char key[80];
    memset(key, 'k', sizeof(key) - 1);
    key[sizeof(key) - 1] = '\0';
    for (int i = 0; i < 70; i++)
        eapps_prefs_set_int(p, key, i);
    ASSERT_EQ(eapps_prefs_get_int(p, key, -1), -1, "an over-long key is refused, not stored cut short");
    eapps_prefs_set_string(p, "normal", "kept");
    ASSERT_STR_EQ(eapps_prefs_get_string(p, "normal", "lost"), "kept",
                  "refused long keys use up no slots");

    char max_key[64];
    memset(max_key, 'm', sizeof(max_key) - 1);
    max_key[sizeof(max_key) - 1] = '\0';
    eapps_prefs_set_string(p, max_key, "fits");
    ASSERT_STR_EQ(eapps_prefs_get_string(p, max_key, ""), "fits", "a 63-byte key still fits");
    eapps_prefs_deinit(p);
    remove("edge_longkey.ini");
}

/* Regression: keys holding '=' or a line break, and values holding a line
 * break, were written as-is, so on the next load they came back as different
 * keys: "a=b" -> "v" reloaded as a = "b=v", and a value of "x\ninjected=1"
 * created a key called "injected". */
static void test_unstorable_text(void) {
    TEST_SUITE("keys and values that do not fit one key=value line");
    remove("edge_inject.ini");
    eapps_prefs_t *p = eapps_prefs_init("edge_inject");
    ASSERT_NOT_NULL_RETURN(p, "init");
    eapps_prefs_set_string(p, "a=b", "v");
    eapps_prefs_set_string(p, "line\nbreak", "v");
    eapps_prefs_set_string(p, "theme", "dark\ninjected=1");
    eapps_prefs_set_string(p, "cr", "x\ry");
    eapps_prefs_set_string(p, "good", "value");
    ASSERT_STR_EQ(eapps_prefs_get_string(p, "a=b", "def"), "def", "key with '=' is refused");
    ASSERT_STR_EQ(eapps_prefs_get_string(p, "theme", "def"), "def", "value with a newline is refused");
    ASSERT_TRUE(eapps_prefs_save(p), "save");
    eapps_prefs_deinit(p);

    p = eapps_prefs_init("edge_inject");
    ASSERT_NOT_NULL_RETURN(p, "reload");
    ASSERT_STR_EQ(eapps_prefs_get_string(p, "a", "def"), "def", "no key 'a' appears after reload");
    ASSERT_STR_EQ(eapps_prefs_get_string(p, "injected", "def"), "def", "no injected key appears after reload");
    ASSERT_STR_EQ(eapps_prefs_get_string(p, "break", "def"), "def", "no key from a split key line");
    ASSERT_STR_EQ(eapps_prefs_get_string(p, "good", ""), "value", "ordinary keys still persist");
    eapps_prefs_deinit(p);
    ASSERT_EQ(count_lines("edge_inject.ini"), 1, "only the ordinary key is on disk");
    remove("edge_inject.ini");
}

int main(void) {
    test_null_handling();
    test_values();
    test_bool_parsing();
    test_file_format();
    test_capacity();
    test_long_key();
    test_unstorable_text();
    TEST_EXIT();
}
