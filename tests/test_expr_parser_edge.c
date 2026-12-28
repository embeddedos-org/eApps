// SPDX-License-Identifier: MIT
// Edge-case and regression tests for core/common/src/expr_parser.c.
// test_expr_parser.c covers one example per operator and function; this file
// covers associativity, nesting, number forms, every error code, the memory
// register and function names longer than the parser's name buffer.
//
// Left to other pull requests, so not asserted here: a leading minus before
// ^ (-2^2, #279), very deep nesting (#280), and NaN/infinite results such as
// sqrt(-1) (#342).
#include "eapps_test.h"
#include "eapps/expr_parser.h"

static eapps_expr_ctx_t ctx;

static void check_value(const char *expr, double expected, const char *msg) {
    double r = 12345.0;
    eapps_expr_error_t err = eapps_expr_eval(&ctx, expr, &r);
    ASSERT_EQ(err, EAPPS_EXPR_OK, msg);
    ASSERT_FLOAT_EQ(r, expected, 1e-9, msg);
}

static void check_error(const char *expr, eapps_expr_error_t expected, const char *msg) {
    double r = 0.0;
    ASSERT_EQ(eapps_expr_eval(&ctx, expr, &r), expected, msg);
}

static void test_precedence_and_associativity(void) {
    TEST_SUITE("precedence and associativity");
    check_value("2+3*4^2", 50.0, "^ before * before +");
    check_value("2^3^2", 512.0, "^ is right-associative");
    check_value("100/10/5", 2.0, "/ is left-associative");
    check_value("10-4-3", 3.0, "- is left-associative");
    check_value("2*3%4", 2.0, "* and % share a level, left to right");
    check_value("18/3*2", 12.0, "/ and * share a level, left to right");
    check_value("((((1+2))))*3", 9.0, "redundant parentheses");
    check_value("(2+3)*(4-1)", 15.0, "two groups");
}

static void test_unary_signs(void) {
    TEST_SUITE("unary signs");
    check_value("-3+5", 2.0, "leading minus");
    check_value("--3", 3.0, "double minus");
    check_value("+-3", -3.0, "plus then minus");
    check_value("-(2+3)", -5.0, "minus before a group");
    check_value("2*-3", -6.0, "minus after an operator");
    check_value("2--3", 5.0, "binary minus then unary minus");
    check_value("2^-1", 0.5, "negative exponent");
    check_value("(-2)^2", 4.0, "parenthesised negative base");
}

static void test_number_forms(void) {
    TEST_SUITE("number forms");
    check_value("1e3", 1000.0, "exponent form");
    check_value("2.5e-1", 0.25, "negative exponent form");
    check_value("1E2", 100.0, "upper-case exponent");
    check_value(".5", 0.5, "leading dot");
    check_value("5.", 5.0, "trailing dot");
    check_value("007", 7.0, "leading zeros");
    check_value("  \t 2 +\t3  ", 5.0, "spaces and tabs around tokens");
}

static void test_functions_and_constants(void) {
    TEST_SUITE("functions and constants");
    check_value("sqrt(abs(-16))", 4.0, "nested functions");
    check_value("sqrt ( 9 )", 3.0, "space between name and parenthesis");
    check_value("exp(0)", 1.0, "exp(0)");
    check_value("ln(e)", 1.0, "ln(e)");
    check_value("log(1000)", 3.0, "log is base 10");
    check_value("tan(0)", 0.0, "tan(0)");
    check_value("cos(pi)", -1.0, "cos(pi)");
    check_value("sin(pi/2)", 1.0, "sin takes radians");
    check_value("2*pi", 2.0 * 3.14159265358979323846, "pi in an expression");
    check_value("sqrt(2)^2", 2.0, "function result as a base");
    check_value("-7%3", -1.0, "% keeps the sign of the dividend");
    check_value("7.5%2", 1.5, "% on fractions");
}

static void test_errors(void) {
    TEST_SUITE("error codes");
    check_error("", EAPPS_EXPR_ERR_EMPTY, "empty string");
    check_error("   \t", EAPPS_EXPR_ERR_EMPTY, "only whitespace");
    check_error("2+", EAPPS_EXPR_ERR_SYNTAX, "missing right operand");
    check_error("*2", EAPPS_EXPR_ERR_SYNTAX, "missing left operand");
    check_error("2 3", EAPPS_EXPR_ERR_SYNTAX, "two numbers in a row");
    check_error("()", EAPPS_EXPR_ERR_SYNTAX, "empty parentheses");
    check_error(")", EAPPS_EXPR_ERR_SYNTAX, "lone closing parenthesis");
    check_error("(1+2))", EAPPS_EXPR_ERR_SYNTAX, "extra closing parenthesis");
    check_error("2pi", EAPPS_EXPR_ERR_SYNTAX, "no implicit multiplication");
    check_error("sin", EAPPS_EXPR_ERR_SYNTAX, "function without arguments");
    check_error("2 $ 3", EAPPS_EXPR_ERR_SYNTAX, "unknown operator");
    check_error("((1)", EAPPS_EXPR_ERR_PAREN_MISMATCH, "unclosed group");
    check_error("sqrt(4", EAPPS_EXPR_ERR_PAREN_MISMATCH, "unclosed function call");
    check_error("0/0", EAPPS_EXPR_ERR_DIV_ZERO, "0/0");
    check_error("5%0", EAPPS_EXPR_ERR_DIV_ZERO, "modulo zero");
    check_error("1/(1-1)", EAPPS_EXPR_ERR_DIV_ZERO, "divisor computed as zero");
    check_error("1/-0", EAPPS_EXPR_ERR_DIV_ZERO, "negative zero divisor");
    check_error("2+3*4/0", EAPPS_EXPR_ERR_DIV_ZERO, "division by zero deep in an expression");
    check_error("SIN(0)", EAPPS_EXPR_ERR_UNKNOWN_FUNC, "function names are case-sensitive");
    check_error("foo(1/0)", EAPPS_EXPR_ERR_DIV_ZERO, "argument error comes first");

    double r;
    ASSERT_EQ(eapps_expr_eval(&ctx, NULL, &r), EAPPS_EXPR_ERR_EMPTY, "NULL expression");
    ASSERT_EQ(eapps_expr_eval(&ctx, "1+1", NULL), EAPPS_EXPR_ERR_EMPTY, "NULL result");
    ASSERT_EQ(eapps_expr_eval(NULL, "1+1", &r), EAPPS_EXPR_OK, "NULL context is allowed");
    ASSERT_FLOAT_EQ(r, 2.0, 0.0, "NULL context still evaluates");
}

static void test_long_function_names(void) {
    TEST_SUITE("long function names");
    /* The parser keeps 15 letters of a name. A name that fits is reported as
     * an unknown function; a longer one used to leave its remaining letters
     * in the input, so it was reported as a syntax error instead. */
    check_error("abcdefghijklmno(1)", EAPPS_EXPR_ERR_UNKNOWN_FUNC, "15-letter unknown function");
    check_error("abcdefghijklmnop(1)", EAPPS_EXPR_ERR_UNKNOWN_FUNC, "16-letter unknown function");
    check_error("sqrtsqrtsqrtsqrtsqrt(4)", EAPPS_EXPR_ERR_UNKNOWN_FUNC,
                "long name starting with a real function");
    check_error("abcdefghijklmnopqrstuvwxyz", EAPPS_EXPR_ERR_SYNTAX,
                "long name without arguments is a syntax error, like a short one");
    /* the whole name is consumed, so nothing of it is left to parse after */
    check_error("pipipipipipipipipi", EAPPS_EXPR_ERR_SYNTAX, "long name is not read as pi");
}

static void test_memory(void) {
    TEST_SUITE("memory register");
    eapps_expr_ctx_t m;
    double out = -1.0;
    eapps_expr_ctx_init(&m);
    ASSERT_FALSE(m.has_memory, "fresh context has no memory");
    eapps_expr_mem_recall(&m, &out);
    ASSERT_FLOAT_EQ(out, 0.0, 0.0, "fresh memory recalls 0");

    eapps_expr_mem_add(&m, 2.5);
    eapps_expr_mem_add(&m, 2.5);
    eapps_expr_mem_sub(&m, 1.0);
    eapps_expr_mem_recall(&m, &out);
    ASSERT_FLOAT_EQ(out, 4.0, 1e-12, "M+ M+ M- accumulate");
    ASSERT_TRUE(m.has_memory, "has_memory after M+");

    eapps_expr_mem_clear(&m);
    eapps_expr_mem_sub(&m, 3.0);
    eapps_expr_mem_recall(&m, &out);
    ASSERT_FLOAT_EQ(out, -3.0, 0.0, "M- on cleared memory goes negative");
    ASSERT_TRUE(m.has_memory, "has_memory after M-");

    eapps_expr_mem_clear(&m);
    ASSERT_FALSE(m.has_memory, "MC clears has_memory");

    /* evaluating does not touch the memory register */
    eapps_expr_mem_add(&m, 7.0);
    double r;
    eapps_expr_eval(&m, "1+1", &r);
    eapps_expr_mem_recall(&m, &out);
    ASSERT_FLOAT_EQ(out, 7.0, 0.0, "eval leaves memory alone");

    /* NULL arguments are ignored */
    eapps_expr_ctx_init(NULL);
    eapps_expr_mem_add(NULL, 1.0);
    eapps_expr_mem_sub(NULL, 1.0);
    eapps_expr_mem_clear(NULL);
    eapps_expr_mem_recall(NULL, &out);
    eapps_expr_mem_recall(&m, NULL);
    ASSERT_TRUE(1, "NULL arguments to memory functions are ignored");
}

static void test_error_strings(void) {
    TEST_SUITE("error strings");
    ASSERT_STR_EQ(eapps_expr_error_str(EAPPS_EXPR_OK), "OK", "OK");
    ASSERT_STR_EQ(eapps_expr_error_str(EAPPS_EXPR_ERR_SYNTAX), "Syntax error", "syntax");
    ASSERT_STR_EQ(eapps_expr_error_str(EAPPS_EXPR_ERR_DIV_ZERO), "Division by zero", "div zero");
    ASSERT_STR_EQ(eapps_expr_error_str(EAPPS_EXPR_ERR_UNKNOWN_FUNC), "Unknown function", "func");
    ASSERT_STR_EQ(eapps_expr_error_str(EAPPS_EXPR_ERR_PAREN_MISMATCH), "Parenthesis mismatch",
                  "paren");
    ASSERT_STR_EQ(eapps_expr_error_str(EAPPS_EXPR_ERR_EMPTY), "Empty expression", "empty");
    ASSERT_STR_EQ(eapps_expr_error_str((eapps_expr_error_t)999), "Unknown error",
                  "out-of-range code");
}

int main(void) {
    printf("eApps expr_parser edge-case tests\n");
    eapps_expr_ctx_init(&ctx);
    test_precedence_and_associativity();
    test_unary_signs();
    test_number_forms();
    test_functions_and_constants();
    test_errors();
    test_long_function_names();
    test_memory();
    test_error_strings();
    TEST_EXIT();
}
