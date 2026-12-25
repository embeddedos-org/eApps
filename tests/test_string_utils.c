// SPDX-License-Identifier: MIT
#include <stdio.h>
#include <string.h>
#include "../core/common/include/eapps/string_utils.h"

#define EAPPS_ASSERT(cond, msg) do { \
    if (!(cond)) { fprintf(stderr, "FAIL: %s (%s:%d)\n", msg, __FILE__, __LINE__); failures++; } \
    else { passes++; } \
} while(0)

static int passes = 0, failures = 0;

static void test_truncate(void) {
    char buf[16];
    eapps_str_truncate("Hello", buf, 10);
    EAPPS_ASSERT(strcmp(buf, "Hello") == 0, "no truncation");

    eapps_str_truncate("Hello World This Is Long", buf, 10);
    EAPPS_ASSERT(strcmp(buf, "Hello W...") == 0, "truncated");
}

static void test_base64(void) {
    const uint8_t data[] = "Hello";
    char encoded[32];
    uint8_t decoded[32];

    int elen = eapps_base64_encode(data, 5, encoded, sizeof(encoded));
    EAPPS_ASSERT(elen > 0, "b64 encode");
    EAPPS_ASSERT(strcmp(encoded, "SGVsbG8=") == 0, "b64 encode value");

    int dlen = eapps_base64_decode(encoded, decoded, sizeof(decoded));
    EAPPS_ASSERT(dlen == 5, "b64 decode len");
    EAPPS_ASSERT(memcmp(decoded, "Hello", 5) == 0, "b64 roundtrip");
}

static void test_base64_decode_rejects_invalid(void) {
    uint8_t out[32];
    /* a character outside the alphabet in the 3rd or 4th place of a quad */
    EAPPS_ASSERT(eapps_base64_decode("SGVsbG8!", out, sizeof(out)) == -1, "b64 reject '!' in 4th place");
    EAPPS_ASSERT(eapps_base64_decode("SGVsbG!=", out, sizeof(out)) == -1, "b64 reject '!' in 3rd place");
    EAPPS_ASSERT(eapps_base64_decode("SGVsbG 8", out, sizeof(out)) == -1, "b64 reject space");
    /* padding followed by data, inside a quad or before another quad */
    EAPPS_ASSERT(eapps_base64_decode("SG=k", out, sizeof(out)) == -1, "b64 reject data after '='");
    EAPPS_ASSERT(eapps_base64_decode("SGk=SGk=", out, sizeof(out)) == -1, "b64 reject quad after padding");
    EAPPS_ASSERT(eapps_base64_decode("====", out, sizeof(out)) == -1, "b64 reject padding only");
    /* valid input still decodes */
    EAPPS_ASSERT(eapps_base64_decode("SGk=", out, sizeof(out)) == 2 && memcmp(out, "Hi", 2) == 0, "b64 one pad");
    EAPPS_ASSERT(eapps_base64_decode("SA==", out, sizeof(out)) == 1 && out[0] == 'H', "b64 two pads");
    EAPPS_ASSERT(eapps_base64_decode("SGVsbG8h", out, sizeof(out)) == 6 && memcmp(out, "Hello!", 6) == 0, "b64 no pad");
    EAPPS_ASSERT(eapps_base64_decode("", out, sizeof(out)) == 0, "b64 empty");
}

static void test_base64_decode_short_buffer(void) {
    uint8_t out[8];
    /* "SGVsbG8h" is 6 bytes ("Hello!"): a smaller buffer is an error, as it is
     * for eapps_base64_encode, not a silently shortened result */
    EAPPS_ASSERT(eapps_base64_decode("SGVsbG8h", out, 3) == -1, "b64 decode rejects a 3-byte buffer for 6 bytes");
    EAPPS_ASSERT(eapps_base64_decode("SGVsbG8h", out, 5) == -1, "b64 decode rejects a 5-byte buffer for 6 bytes");
    EAPPS_ASSERT(eapps_base64_decode("SGk=", out, 1) == -1, "b64 decode rejects a 1-byte buffer for 2 bytes");
    EAPPS_ASSERT(eapps_base64_decode("SGVsbG8h", out, 0) == -1, "b64 decode rejects an empty buffer");
    /* a buffer of exactly the decoded size is enough */
    EAPPS_ASSERT(eapps_base64_decode("SGVsbG8h", out, 6) == 6 && memcmp(out, "Hello!", 6) == 0, "b64 decode exact buffer");
    EAPPS_ASSERT(eapps_base64_decode("SGk=", out, 2) == 2 && memcmp(out, "Hi", 2) == 0, "b64 decode exact buffer, one pad");
    EAPPS_ASSERT(eapps_base64_decode("SA==", out, 1) == 1 && out[0] == 'H', "b64 decode exact buffer, two pads");
}

static void test_hexdump_exact_buffer(void) {
    const uint8_t data[] = {0xDE, 0xAD, 0xBE};
    char out[16];
    /* "DE AD BE" is 8 characters plus the terminator: 3 bytes per input byte */
    eapps_hexdump(data, 3, out, 9);
    EAPPS_ASSERT(strcmp(out, "DE AD BE") == 0, "hexdump fits a buffer of exactly 3*len");
    eapps_hexdump(data, 1, out, 3);
    EAPPS_ASSERT(strcmp(out, "DE") == 0, "hexdump one byte into 3 bytes");
    /* a short buffer still keeps only whole bytes */
    eapps_hexdump(data, 3, out, 8);
    EAPPS_ASSERT(strcmp(out, "DE AD") == 0, "hexdump drops the byte that does not fit");
    eapps_hexdump(data, 3, out, 2);
    EAPPS_ASSERT(strcmp(out, "") == 0, "hexdump buffer too small for one byte");
    eapps_hexdump(data, 3, out, sizeof(out));
    EAPPS_ASSERT(strcmp(out, "DE AD BE") == 0, "hexdump roomy buffer");
}

static void test_case_insensitive(void) {
    EAPPS_ASSERT(eapps_str_contains_ci("Hello World", "hello") == true, "ci search found");
    EAPPS_ASSERT(eapps_str_contains_ci("Hello World", "xyz") == false, "ci search not found");
}

static void test_to_lower_upper(void) {
    char buf[16] = "Hello";
    eapps_str_to_lower(buf);
    EAPPS_ASSERT(strcmp(buf, "hello") == 0, "to_lower");

    eapps_str_to_upper(buf);
    EAPPS_ASSERT(strcmp(buf, "HELLO") == 0, "to_upper");
}

int main(void) {
    test_truncate();
    test_base64();
    test_base64_decode_rejects_invalid();
    test_base64_decode_short_buffer();
    test_hexdump_exact_buffer();
    test_case_insensitive();
    test_to_lower_upper();
    printf("test_string_utils: %d passed, %d failed\n", passes, failures);
    return failures > 0 ? 1 : 0;
}
