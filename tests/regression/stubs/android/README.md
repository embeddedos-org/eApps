Small stand-ins for the NDK and LVGL headers that `port/android/*.c` includes.
The regression tests compile the port against them on a desktop compiler. They
declare only what the port uses, and they do not replace a build with the NDK.
