// SPDX-License-Identifier: MIT
// Minesweeper — EoS LVGL Application
#include "minesweeper.h"
#include <stdbool.h>
#include <string.h>

#define MS_W 9
#define MS_H 9
#define MS_MINES 10
typedef struct {
    uint8_t board[MS_H][MS_W]; /* bit0=mine bit1=revealed bit2=flagged */
    int revealed, flags;
    lv_obj_t *btns[MS_H][MS_W];
    lv_obj_t *lbl_status;
    bool game_over;
    lv_timer_t *timer;
} ms_ctx_t;
static ms_ctx_t ctx;

/* Revealed cells and the cell text are painted by the grid's draw callback
 * rather than with a label or a state change per button: 81 buttons already
 * take most of LVGL's 64 KiB pool (lv_conf.h LV_MEM_SIZE), and 71 labels, or
 * the style transitions a state change starts on every revealed button, do
 * not fit in what is left. */
static const char *ms_cell_glyph(int r, int c) {
    static const char *const digits[9] = { NULL, "1", "2", "3", "4", "5", "6", "7", "8" };
    if (ctx.board[r][c] & 4) return "F";
    if ((ctx.board[r][c] & 1) && ctx.game_over) return "*";
    if (!(ctx.board[r][c] & 2)) return NULL;
    int n = 0;
    for (int dr = -1; dr <= 1; dr++) for (int dc = -1; dc <= 1; dc++) {
        int rr = r + dr, cc = c + dc;
        if (rr >= 0 && rr < MS_H && cc >= 0 && cc < MS_W && (ctx.board[rr][cc] & 1)) n++;
    }
    return digits[n];
}

static void ms_draw_cb(lv_event_t *e) {
    lv_obj_t *grid = lv_event_get_target(e);
    lv_draw_rect_dsc_t bg;
    lv_draw_rect_dsc_init(&bg);
    bg.bg_color = lv_palette_lighten(LV_PALETTE_GREY, 3);
    bg.radius = lv_obj_get_style_radius(ctx.btns[0][0], LV_PART_MAIN);
    lv_draw_label_dsc_t dsc;
    lv_draw_label_dsc_init(&dsc);
    lv_obj_init_draw_label_dsc(grid, LV_PART_MAIN, &dsc);
    dsc.align = LV_TEXT_ALIGN_CENTER;
    int32_t line_h = lv_font_get_line_height(dsc.font);
    for (int r = 0; r < MS_H; r++) for (int c = 0; c < MS_W; c++) {
        lv_area_t a;
        lv_obj_get_coords(ctx.btns[r][c], &a);
        if (ctx.board[r][c] & 2) lv_draw_rect(lv_event_get_layer(e), &bg, &a);
        const char *glyph = ms_cell_glyph(r, c);
        if (!glyph) continue;
        a.y1 += (lv_area_get_height(&a) - line_h) / 2;
        dsc.text = glyph;
        lv_draw_label(lv_event_get_layer(e), &dsc, &a);
    }
}

/* Reveal one cell; a cell with no mines around it reveals its neighbours too. */
static void ms_reveal(int r, int c) {
    if (r < 0 || r >= MS_H || c < 0 || c >= MS_W || (ctx.board[r][c] & 6)) return;
    ctx.board[r][c] |= 2;
    ctx.revealed++;
    if (ms_cell_glyph(r, c)) return;
    for (int dr = -1; dr <= 1; dr++) for (int dc = -1; dc <= 1; dc++) ms_reveal(r + dr, c + dc);
}

/* The cell buttons bubble their input events up to the grid. A short click
 * reveals, a long press toggles a flag. A long press is followed by
 * LV_EVENT_CLICKED but not LV_EVENT_SHORT_CLICKED, so flagging never reveals. */
static void ms_cell_cb(lv_event_t *e) {
    lv_obj_t *btn = lv_event_get_target(e);
    int r = 0, c = 0;
    while (r < MS_H && ctx.btns[r][c] != btn) if (++c == MS_W) { c = 0; r++; }
    if (r == MS_H || ctx.game_over || (ctx.board[r][c] & 2)) return;
    if (lv_event_get_code(e) == LV_EVENT_LONG_PRESSED) {
        ctx.board[r][c] ^= 4;
        ctx.flags += (ctx.board[r][c] & 4) ? 1 : -1;
        lv_label_set_text_fmt(ctx.lbl_status, "Flags: %d / %d", ctx.flags, MS_MINES);
    } else if (ctx.board[r][c] & 4) {
        return;
    } else if (ctx.board[r][c] & 1) {
        ctx.game_over = true;
        lv_label_set_text(ctx.lbl_status, "Boom! Game over");
    } else {
        ms_reveal(r, c);
        if (ctx.revealed == MS_W * MS_H - MS_MINES) {
            ctx.game_over = true;
            lv_label_set_text(ctx.lbl_status, "You win!");
        }
    }
    lv_obj_invalidate(lv_event_get_current_target(e));
}


static bool minesweeper_init(lv_obj_t *parent) {

    memset(&ctx, 0, sizeof(ctx));
    /* place mines */
    int placed = 0;
    uint32_t seed = 12345;
    while (placed < MS_MINES) {
        seed = seed * 1103515245 + 12345;
        int r = (seed >> 16) % MS_H;
        seed = seed * 1103515245 + 12345;
        int c = (seed >> 16) % MS_W;
        if (!(ctx.board[r][c] & 1)) { ctx.board[r][c] |= 1; placed++; }
    }
    lv_obj_t *grid = lv_obj_create(parent);
    lv_obj_set_size(grid, MS_W * 32 + 8, MS_H * 32 + 8);
    lv_obj_align(grid, LV_ALIGN_CENTER, 0, 20);
    lv_obj_set_layout(grid, LV_LAYOUT_GRID);
    for (int r = 0; r < MS_H; r++) for (int c = 0; c < MS_W; c++) {
        ctx.btns[r][c] = lv_btn_create(grid);
        lv_obj_set_size(ctx.btns[r][c], 28, 28);
        lv_obj_add_flag(ctx.btns[r][c], LV_OBJ_FLAG_EVENT_BUBBLE);
    }
    lv_obj_add_event_cb(grid, ms_cell_cb, LV_EVENT_SHORT_CLICKED, NULL);
    lv_obj_add_event_cb(grid, ms_cell_cb, LV_EVENT_LONG_PRESSED, NULL);
    lv_obj_add_event_cb(grid, ms_draw_cb, LV_EVENT_DRAW_POST, NULL);
    ctx.lbl_status = lv_label_create(parent);
    lv_obj_align(ctx.lbl_status, LV_ALIGN_TOP_MID, 0, 8);
    lv_label_set_text(ctx.lbl_status, "Minesweeper — Click to reveal");
    return true;

}
static void minesweeper_deinit(void) {
    if (ctx.timer) { lv_timer_del(ctx.timer); ctx.timer = NULL; }
}
static void minesweeper_on_show(void) { }
static void minesweeper_on_hide(void) { }
const eapps_app_info_t minesweeper_info = {
    .id = "minesweeper", .name = "Minesweeper", .icon = "msw",
    .description = "Classic minesweeper", .category = EAPPS_CAT_GAMES, .version = "2.0.0",
};
const eapps_app_lifecycle_t minesweeper_lifecycle = {
    .init = minesweeper_init, .deinit = minesweeper_deinit,
    .on_show = minesweeper_on_show, .on_hide = minesweeper_on_hide,
};
