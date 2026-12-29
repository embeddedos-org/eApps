/* Stand-in for LVGL 9.2: only what port/android uses. See README.md. */
#ifndef STUB_LVGL_H
#define STUB_LVGL_H
#include <stdbool.h>
#include <stdint.h>

typedef struct { uint8_t blue, green, red; } lv_color_t;
typedef struct { int32_t x1, y1, x2, y2; } lv_area_t;
typedef struct { int32_t x, y; } lv_point_t;
typedef struct lv_display_t lv_display_t;
typedef struct lv_indev_t lv_indev_t;
typedef struct lv_obj_t lv_obj_t;
typedef enum { LV_INDEV_STATE_RELEASED, LV_INDEV_STATE_PRESSED } lv_indev_state_t;
typedef struct { lv_point_t point; lv_indev_state_t state; } lv_indev_data_t;
typedef enum { LV_INDEV_TYPE_POINTER = 1 } lv_indev_type_t;
typedef enum { LV_DISPLAY_RENDER_MODE_PARTIAL } lv_display_render_mode_t;
/* lv_conf.h sets LV_COLOR_DEPTH 16, so the native format is RGB565. */
#define LV_COLOR_FORMAT_NATIVE 0x12
typedef void (*lv_display_flush_cb_t)(lv_display_t *, const lv_area_t *, uint8_t *);
typedef void (*lv_indev_read_cb_t)(lv_indev_t *, lv_indev_data_t *);

static inline int32_t lv_area_get_width(const lv_area_t *a) { return a->x2 - a->x1 + 1; }
static inline int32_t lv_area_get_height(const lv_area_t *a) { return a->y2 - a->y1 + 1; }
static inline uint8_t lv_color_format_get_size(int cf) { (void)cf; return 2; }

void lv_init(void);
void lv_deinit(void);
uint32_t lv_timer_handler(void);
void lv_tick_set_cb(uint32_t (*cb)(void));
lv_obj_t *lv_screen_active(void);
void lv_obj_invalidate(const lv_obj_t *obj);
lv_display_t *lv_display_create(int32_t w, int32_t h);
void lv_display_delete(lv_display_t *disp);
void lv_display_set_buffers(lv_display_t *disp, void *buf1, void *buf2, uint32_t size,
                            lv_display_render_mode_t mode);
void lv_display_set_flush_cb(lv_display_t *disp, lv_display_flush_cb_t cb);
void lv_display_flush_ready(lv_display_t *disp);
lv_indev_t *lv_indev_create(void);
void lv_indev_delete(lv_indev_t *indev);
void lv_indev_set_type(lv_indev_t *indev, lv_indev_type_t type);
void lv_indev_set_read_cb(lv_indev_t *indev, lv_indev_read_cb_t cb);
#endif
