/* Stand-in for the NDK header of the same name. See ../README.md. */
#ifndef STUB_ANDROID_LOG_H
#define STUB_ANDROID_LOG_H
enum { ANDROID_LOG_INFO = 4, ANDROID_LOG_ERROR = 6 };
int __android_log_print(int prio, const char *tag, const char *fmt, ...);
#endif
