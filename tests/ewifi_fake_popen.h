// SPDX-License-Identifier: MIT
// Copyright (c) 2026 EoS Project

/**
 * @file ewifi_fake_popen.h
 * @brief Compile one OS branch of ewifi_passwords.c against canned command output.
 *
 * ewifi_passwords.c reads saved credentials by running netsh, nmcli,
 * networksetup and security through popen(), and picks the branch with
 * _WIN32 / __linux__ / __APPLE__. A test defines exactly one of
 * EWIFI_FAKE_OS_WINDOWS, EWIFI_FAKE_OS_LINUX or EWIFI_FAKE_OS_MACOS and then
 * includes this header, which routes popen()/pclose() to fake_popen() and
 * includes the source file with that branch selected. No real command runs.
 *
 * The Windows branch includes <windows.h>, so a target built with
 * EWIFI_FAKE_OS_WINDOWS on a non-Windows host also needs tests/ewifi_win_stub
 * on its include path. The fake uses tmpfile(), so the tests are built on
 * UNIX hosts only (tests/CMakeLists.txt).
 */

#ifndef EWIFI_FAKE_POPEN_H
#define EWIFI_FAKE_POPEN_H

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>

#include "ewifi.h"

#define FAKE_MAX_RULES 16
#define FAKE_MAX_CMDS  32
#define FAKE_CMD_LEN   512

/* A command whose text contains `match` reads `output`. First match wins. */
static const char *fake_match[FAKE_MAX_RULES];
static const char *fake_output[FAKE_MAX_RULES];
static int fake_rule_count;

/* Every command line handed to popen(), in order. */
static char fake_cmds[FAKE_MAX_CMDS][FAKE_CMD_LEN];
static int fake_cmd_count;

static void fake_reset(void)
{
    fake_rule_count = 0;
    fake_cmd_count = 0;
}

static void fake_on(const char *match, const char *output)
{
    if (fake_rule_count < FAKE_MAX_RULES) {
        fake_match[fake_rule_count] = match;
        fake_output[fake_rule_count] = output;
        fake_rule_count++;
    }
}

/** True if any command run so far contains @p needle. */
static inline bool fake_ran(const char *needle)
{
    for (int i = 0; i < fake_cmd_count; i++)
        if (strstr(fake_cmds[i], needle)) return true;
    return false;
}

static FILE *fake_popen(const char *cmd, const char *mode)
{
    (void)mode;
    if (fake_cmd_count < FAKE_MAX_CMDS) {
        strncpy(fake_cmds[fake_cmd_count], cmd, FAKE_CMD_LEN - 1);
        fake_cmds[fake_cmd_count][FAKE_CMD_LEN - 1] = '\0';
        fake_cmd_count++;
    }
    FILE *f = tmpfile();
    if (!f) return NULL;
    for (int i = 0; i < fake_rule_count; i++) {
        if (strstr(cmd, fake_match[i])) {
            fputs(fake_output[i], f);
            break;
        }
    }
    rewind(f);
    return f;
}

static int fake_pclose(FILE *f)
{
    return fclose(f);
}

#undef _WIN32
#undef __linux__
#undef __APPLE__

#if defined(EWIFI_FAKE_OS_WINDOWS)
#define _WIN32 1
#define _popen  fake_popen
#define _pclose fake_pclose
#elif defined(EWIFI_FAKE_OS_LINUX)
#define __linux__ 1
#define popen  fake_popen
#define pclose fake_pclose
#elif defined(EWIFI_FAKE_OS_MACOS)
#define __APPLE__ 1
#define popen  fake_popen
#define pclose fake_pclose
#else
#error "define EWIFI_FAKE_OS_WINDOWS, EWIFI_FAKE_OS_LINUX or EWIFI_FAKE_OS_MACOS"
#endif

#include "../apps/ewifi/ewifi_passwords.c"

#endif /* EWIFI_FAKE_POPEN_H */
