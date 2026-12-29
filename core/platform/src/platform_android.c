/*
 * SPDX-License-Identifier: MIT
 * Copyright (c) 2024 Meta Platforms, Inc. and affiliates.
 *
 * Android platform abstraction for eApps.
 */

#if defined(__ANDROID__)

#include "eapps/platform.h"
#include <stdio.h>
#include <time.h>
#include <unistd.h>
#include <sys/system_properties.h>

int eapps_clipboard_get(char *buf, int buf_len)
{
    (void)buf;
    (void)buf_len;
    return -1;
}

int eapps_clipboard_set(const char *text)
{
    (void)text;
    return -1;
}

void eapps_sysinfo_hostname(char *buf, int buf_len)
{
    if(buf == NULL || buf_len <= 0) return;

    char model[128] = {0};
    __system_property_get("ro.product.model", model);

    snprintf(buf, (size_t)buf_len, "%s", model[0] == '\0' ? "Android" : model);
}

void eapps_sysinfo_os(char *buf, int buf_len)
{
    snprintf(buf, (size_t)buf_len, "Android");
}

int eapps_sysinfo_cpu_count(void)
{
    long n = sysconf(_SC_NPROCESSORS_ONLN);
    return (n > 0) ? (int)n : 1;
}

uint64_t eapps_sysinfo_ram_total(void)
{
    long pages = sysconf(_SC_PHYS_PAGES);
    long page_size = sysconf(_SC_PAGE_SIZE);
    if(pages <= 0 || page_size <= 0) return 0;
    return (uint64_t)pages * (uint64_t)page_size;
}

uint32_t eapps_tick_get_ms(void)
{
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (uint32_t)(ts.tv_sec * 1000 + ts.tv_nsec / 1000000);
}

void eapps_keepawake_enable(void)
{
}

void eapps_keepawake_disable(void)
{
}

int eapps_process_launch(const char *cmd)
{
    (void)cmd;
    return -1;
}

#endif /* __ANDROID__ */
