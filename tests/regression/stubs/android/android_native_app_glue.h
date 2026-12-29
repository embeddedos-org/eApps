/* Stand-in for the NDK header of the same name. See README.md. */
#ifndef STUB_ANDROID_NATIVE_APP_GLUE_H
#define STUB_ANDROID_NATIVE_APP_GLUE_H
#include <android/input.h>
#include <android/native_window.h>

struct android_app;
struct android_poll_source {
    int32_t id;
    struct android_app *app;
    void (*process)(struct android_app *app, struct android_poll_source *source);
};
struct android_app {
    void *userData;
    void (*onAppCmd)(struct android_app *app, int32_t cmd);
    int32_t (*onInputEvent)(struct android_app *app, AInputEvent *event);
    ANativeWindow *window;
    int destroyRequested;
};
enum { APP_CMD_INPUT_CHANGED, APP_CMD_INIT_WINDOW, APP_CMD_TERM_WINDOW, APP_CMD_DESTROY = 15 };
#endif
