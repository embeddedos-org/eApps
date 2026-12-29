/* Stand-in for the NDK header of the same name. See ../README.md. */
#ifndef STUB_ANDROID_LOOPER_H
#define STUB_ANDROID_LOOPER_H
#include <stddef.h>
int ALooper_pollAll(int timeout_ms, int *out_fd, int *out_events, void **out_data);
#endif
