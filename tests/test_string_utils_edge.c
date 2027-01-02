// SPDX-License-Identifier: MIT
// Edge-case and regression tests for core/common/src/string_utils.c.
// test_string_utils.c covers the common cases; this file covers the limits:
// empty and NULL input, exact-fit and one-short buffers, every byte value,
// and every input length through a base64 round trip.
#include "eapps_test.h"
#include "eapps/string_utils.h"
#include <stdint.h>

static void test_truncate_edges(void) {
    TEST_SUITE("str_truncate edges");
    char buf[32];

    /* exactly max_len characters: copied whole, no ellipsis */
    memset(buf, 'X', sizeof(buf));
    eapps_str_truncate("abcde", buf, 5);
    ASSERT_STR_EQ(buf, "abcde", "length == max_len is not truncated");

    /* one over: last three visible characters become "..." */
    memset(buf, 'X', sizeof(buf));
    eapps_str_truncate("abcdef", buf, 5);
    ASSERT_STR_EQ(buf, "ab...", "length == max_len+1 gets an ellipsis");
    ASSERT_EQ((int)strlen(buf), 5, "truncated result is max_len long");

    /* max_len 4 is the smallest that keeps one character before "..." */
    eapps_str_truncate("abcdef", buf, 4);
    ASSERT_STR_EQ(buf, "a...", "max_len 4 keeps one character");

    /* max_len of 3 or less has no room for an ellipsis: plain cut */
    eapps_str_truncate("abcdef", buf, 3);
    ASSERT_STR_EQ(buf, "abc", "max_len 3 cuts without ellipsis");
    eapps_str_truncate("abcdef", buf, 1);
    ASSERT_STR_EQ(buf, "a", "max_len 1 keeps one character");

    /* empty source */
    memset(buf, 'X', sizeof(buf));
    eapps_str_truncate("", buf, 5);
    ASSERT_STR_EQ(buf, "", "empty source gives empty string");

    /* max_len 0 and NULL pointers leave dst alone */
    strcpy(buf, "keep");
    eapps_str_truncate("abcdef", buf, 0);
    ASSERT_STR_EQ(buf, "keep", "max_len 0 leaves dst untouched");
    eapps_str_truncate(NULL, buf, 5);
    ASSERT_STR_EQ(buf, "keep", "NULL src leaves dst untouched");
    eapps_str_truncate("abc", NULL, 5); /* must not crash */
    ASSERT_TRUE(1, "NULL dst is ignored");

    /* writes at most max_len + 1 bytes */
    memset(buf, 'X', sizeof(buf));
    eapps_str_truncate("abcdefghijkl", buf, 8);
    ASSERT_STR_EQ(buf, "abcde...", "8-char truncation");
    ASSERT_TRUE(buf[9] == 'X', "nothing written past max_len + 1");
}

static void test_hexdump_edges(void) {
    TEST_SUITE("hexdump edges");
    char out[64];
    const uint8_t all[] = {0x00, 0x7F, 0x80, 0xFF};

    memset(out, 'X', sizeof(out));
    eapps_hexdump(all, sizeof(all), out, sizeof(out));
    ASSERT_STR_EQ(out, "00 7F 80 FF", "extreme byte values, upper-case hex");

    memset(out, 'X', sizeof(out));
    eapps_hexdump(all, 0, out, sizeof(out));
    ASSERT_STR_EQ(out, "", "zero bytes gives empty string");

    /* out_len 0 must not write anything */
    memset(out, 'X', sizeof(out));
    eapps_hexdump(all, 4, out, 0);
    ASSERT_TRUE(out[0] == 'X', "out_len 0 writes nothing");

    /* out_len 1: only room for the terminator */
    eapps_hexdump(all, 4, out, 1);
    ASSERT_STR_EQ(out, "", "out_len 1 gives empty string");

    /* NULL data leaves out alone */
    strcpy(out, "keep");
    eapps_hexdump(NULL, 4, out, sizeof(out));
    ASSERT_STR_EQ(out, "keep", "NULL data is ignored");
}

static void test_base64_known_vectors(void) {
    TEST_SUITE("base64 RFC 4648 vectors");
    /* RFC 4648 section 10 test vectors */
    static const char *plain[] = {"", "f", "fo", "foo", "foob", "fooba", "foobar"};
    static const char *coded[] = {"", "Zg==", "Zm8=", "Zm9v", "Zm9vYg==", "Zm9vYmE=", "Zm9vYmFy"};
    char enc[16];
    uint8_t dec[16];
    for (int i = 0; i < 7; i++) {
        size_t n = strlen(plain[i]);
        int elen = eapps_base64_encode((const uint8_t *)plain[i], n, enc, sizeof(enc));
        ASSERT_EQ(elen, (int)strlen(coded[i]), "encode length matches RFC vector");
        ASSERT_STR_EQ(enc, coded[i], "encode matches RFC vector");
        int dlen = eapps_base64_decode(coded[i], dec, sizeof(dec));
        ASSERT_EQ(dlen, (int)n, "decode length matches RFC vector");
        ASSERT_TRUE(memcmp(dec, plain[i], n) == 0, "decode matches RFC vector");
    }
}

static void test_base64_round_trip_all_bytes(void) {
    TEST_SUITE("base64 round trip");
    uint8_t src[256], dec[256];
    char enc[4 * ((256 + 2) / 3) + 1];
    for (int i = 0; i < 256; i++) src[i] = (uint8_t)i;

    /* every length 0..256 covers all three padding cases repeatedly */
    int bad = 0;
    for (size_t n = 0; n <= 256; n++) {
        int elen = eapps_base64_encode(src, n, enc, sizeof(enc));
        if (elen != (int)(4 * ((n + 2) / 3))) { bad++; continue; }
        int dlen = eapps_base64_decode(enc, dec, sizeof(dec));
        if (dlen != (int)n || memcmp(src, dec, n) != 0) bad++;
    }
    ASSERT_EQ(bad, 0, "every length 0..256 survives encode+decode");

    /* all 64 alphabet characters appear when encoding 0..255 */
    eapps_base64_encode(src, 256, enc, sizeof(enc));
    ASSERT_TRUE(strchr(enc, '+') != NULL && strchr(enc, '/') != NULL,
                "'+' and '/' are used for values 62 and 63");
}

static void test_base64_encode_buffer_limits(void) {
    TEST_SUITE("base64 encode buffer limits");
    const uint8_t data[] = "abc";
    char enc[8];

    /* "abc" needs 4 characters plus the terminator: exactly 5 is enough */
    ASSERT_EQ(eapps_base64_encode(data, 3, enc, 5), 4, "exact-fit buffer accepted");
    ASSERT_STR_EQ(enc, "YWJj", "exact-fit buffer result");

    /* one byte short of room for the terminator is refused */
    memset(enc, 'X', sizeof(enc));
    ASSERT_EQ(eapps_base64_encode(data, 3, enc, 4), -1, "one-short buffer refused");
    ASSERT_TRUE(enc[0] == 'X', "refused encode writes nothing");

    ASSERT_EQ(eapps_base64_encode(NULL, 3, enc, sizeof(enc)), -1, "NULL src refused");
    ASSERT_EQ(eapps_base64_encode(data, 3, NULL, sizeof(enc)), -1, "NULL dst refused");
    ASSERT_EQ(eapps_base64_encode(data, 0, enc, 1), 0, "empty input needs only the terminator");
    ASSERT_STR_EQ(enc, "", "empty input encodes to empty string");
}

static void test_base64_decode_rejects(void) {
    TEST_SUITE("base64 decode rejects");
    uint8_t out[16];
    ASSERT_EQ(eapps_base64_decode("Zg=", out, sizeof(out)), -1, "length not a multiple of 4");
    ASSERT_EQ(eapps_base64_decode("Z", out, sizeof(out)), -1, "single character");
    ASSERT_EQ(eapps_base64_decode("Zg==Zg==", out, sizeof(out)), -1, "padding in the middle");
    ASSERT_EQ(eapps_base64_decode("Z=g=", out, sizeof(out)), -1, "pad before data in a quad");
    ASSERT_EQ(eapps_base64_decode("=Zg=", out, sizeof(out)), -1, "pad in first place");
    ASSERT_EQ(eapps_base64_decode("Zm9v-_==", out, sizeof(out)), -1, "URL-safe alphabet is not base64");
    ASSERT_EQ(eapps_base64_decode("Zm9\xC3", out, sizeof(out)), -1, "non-ASCII byte rejected");
    ASSERT_EQ(eapps_base64_decode(NULL, out, sizeof(out)), -1, "NULL src refused");
    ASSERT_EQ(eapps_base64_decode("Zm9v", NULL, sizeof(out)), -1, "NULL dst refused");
}

static void test_case_conversion_edges(void) {
    TEST_SUITE("case conversion edges");
    char buf[32];

    strcpy(buf, "MiXeD 123 !@#");
    eapps_str_to_lower(buf);
    ASSERT_STR_EQ(buf, "mixed 123 !@#", "to_lower leaves digits and symbols");
    eapps_str_to_upper(buf);
    ASSERT_STR_EQ(buf, "MIXED 123 !@#", "to_upper leaves digits and symbols");

    /* bytes above 0x7F must survive unchanged in the C locale */
    strcpy(buf, "caf\xC3\xA9");
    eapps_str_to_upper(buf);
    ASSERT_STR_EQ(buf, "CAF\xC3\xA9", "UTF-8 bytes are left alone by to_upper");
    eapps_str_to_lower(buf);
    ASSERT_STR_EQ(buf, "caf\xC3\xA9", "UTF-8 bytes are left alone by to_lower");

    buf[0] = '\0';
    eapps_str_to_upper(buf);
    ASSERT_STR_EQ(buf, "", "empty string stays empty");

    eapps_str_to_lower(NULL);
    eapps_str_to_upper(NULL);
    ASSERT_TRUE(1, "NULL is ignored by case conversion");
}

static void test_contains_ci_edges(void) {
    TEST_SUITE("contains_ci edges");
    ASSERT_TRUE(eapps_str_contains_ci("Hello", ""), "empty needle matches");
    ASSERT_TRUE(eapps_str_contains_ci("", ""), "empty needle matches empty haystack");
    ASSERT_FALSE(eapps_str_contains_ci("", "a"), "non-empty needle in empty haystack");
    ASSERT_TRUE(eapps_str_contains_ci("Hello", "HELLO"), "whole string, different case");
    ASSERT_FALSE(eapps_str_contains_ci("Hello", "Hello!"), "needle longer than haystack");
    ASSERT_TRUE(eapps_str_contains_ci("abcXYZ", "xyz"), "match at the very end");
    ASSERT_TRUE(eapps_str_contains_ci("XYZabc", "xyz"), "match at the very start");
    ASSERT_TRUE(eapps_str_contains_ci("aaab", "AAB"), "match after a partial match");
    ASSERT_FALSE(eapps_str_contains_ci("ab", "ba"), "order matters");
    ASSERT_TRUE(eapps_str_contains_ci("caf\xC3\xA9 bar", "\xC3\xA9"), "UTF-8 bytes match exactly");
    ASSERT_FALSE(eapps_str_contains_ci(NULL, "a"), "NULL haystack");
    ASSERT_FALSE(eapps_str_contains_ci("a", NULL), "NULL needle");
}

int main(void) {
    printf("eApps string_utils edge-case tests\n");
    test_truncate_edges();
    test_hexdump_edges();
    test_base64_known_vectors();
    test_base64_round_trip_all_bytes();
    test_base64_encode_buffer_limits();
    test_base64_decode_rejects();
    test_case_conversion_edges();
    test_contains_ci_edges();
    TEST_EXIT();
}
