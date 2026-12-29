/* Stand-in for the NDK header of the same name. See ../README.md. */
#ifndef STUB_ANDROID_INPUT_H
#define STUB_ANDROID_INPUT_H
#include <stddef.h>
#include <stdint.h>

typedef struct AInputEvent AInputEvent;
enum { AINPUT_EVENT_TYPE_KEY = 1, AINPUT_EVENT_TYPE_MOTION = 2 };
enum { AMOTION_EVENT_ACTION_MASK = 0xff };
enum {
    AMOTION_EVENT_ACTION_DOWN, AMOTION_EVENT_ACTION_UP,
    AMOTION_EVENT_ACTION_MOVE, AMOTION_EVENT_ACTION_CANCEL
};
int32_t AInputEvent_getType(const AInputEvent *event);
int32_t AMotionEvent_getAction(const AInputEvent *event);
float AMotionEvent_getX(const AInputEvent *event, size_t pointer);
float AMotionEvent_getY(const AInputEvent *event, size_t pointer);
#endif
