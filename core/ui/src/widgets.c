// SPDX-License-Identifier: MIT
#include "eapps/widgets.h"
#include "eapps/theme.h"
#include "lvgl.h"

#define SCAFFOLD_HEADER_H 40

lv_obj_t *eapps_card_create(lv_obj_t *parent) {
    const eapps_palette_t *p = eapps_theme_get_palette();
    lv_obj_t *card = lv_obj_create(parent);
    lv_obj_set_size(card, LV_PCT(100), LV_SIZE_CONTENT);
    lv_obj_set_style_bg_color(card, lv_color_hex(p->card), 0);
    lv_obj_set_style_bg_opa(card, LV_OPA_COVER, 0);
    lv_obj_set_style_border_color(card, lv_color_hex(p->border), 0);
    lv_obj_set_style_border_width(card, 1, 0);
    lv_obj_set_style_radius(card, 10, 0);
    lv_obj_set_style_pad_all(card, 8, 0);
    lv_obj_set_style_pad_gap(card, 6, 0);
    lv_obj_set_flex_flow(card, LV_FLEX_FLOW_COLUMN);
    return card;
}

lv_obj_t *eapps_button_create(lv_obj_t *parent, const char *text) {
    (void)parent; (void)text;
    return NULL;
}

lv_obj_t *eapps_button_icon_create(lv_obj_t *parent, const char *icon, const char *text) {
    (void)parent; (void)icon; (void)text;
    return NULL;
}

lv_obj_t *eapps_dialog_create(lv_obj_t *parent, const char *title, const char *message) {
    (void)parent; (void)title; (void)message;
    return NULL;
}

/* Full-size page: child 0 is the title bar, child 1 the body that apps fill.
 * An app that wants a bottom bar adds its own to the body, as eRemote does. */
lv_obj_t *eapps_scaffold_create(lv_obj_t *parent, const char *title, bool has_bottom_nav) {
    (void)has_bottom_nav;
    const eapps_palette_t *p = eapps_theme_get_palette();

    lv_obj_t *root = lv_obj_create(parent);
    lv_obj_set_size(root, LV_PCT(100), LV_PCT(100));
    lv_obj_set_style_bg_color(root, lv_color_hex(p->background), 0);
    lv_obj_set_style_bg_opa(root, LV_OPA_COVER, 0);
    lv_obj_set_style_border_width(root, 0, 0);
    lv_obj_set_style_radius(root, 0, 0);
    lv_obj_set_style_pad_all(root, 0, 0);
    lv_obj_set_style_pad_gap(root, 0, 0);
    lv_obj_set_flex_flow(root, LV_FLEX_FLOW_COLUMN);

    lv_obj_t *header = lv_obj_create(root);
    lv_obj_set_size(header, LV_PCT(100), SCAFFOLD_HEADER_H);
    lv_obj_set_style_bg_color(header, lv_color_hex(p->primary), 0);
    lv_obj_set_style_bg_opa(header, LV_OPA_COVER, 0);
    lv_obj_set_style_border_width(header, 0, 0);
    lv_obj_set_style_radius(header, 0, 0);
    lv_obj_t *lbl = lv_label_create(header);
    lv_label_set_text(lbl, title ? title : "");
    lv_obj_set_style_text_color(lbl, lv_color_hex(p->on_primary), 0);
    lv_obj_align(lbl, LV_ALIGN_LEFT_MID, 0, 0);

    lv_obj_t *body = lv_obj_create(root);
    lv_obj_set_width(body, LV_PCT(100));
    lv_obj_set_flex_grow(body, 1);
    lv_obj_set_style_bg_opa(body, LV_OPA_TRANSP, 0);
    lv_obj_set_style_border_width(body, 0, 0);
    lv_obj_set_style_radius(body, 0, 0);
    return root;
}

lv_obj_t *eapps_search_bar_create(lv_obj_t *parent) {
    (void)parent;
    return NULL;
}

lv_obj_t *eapps_text_input_create(lv_obj_t *parent, const char *placeholder) {
    (void)parent; (void)placeholder;
    return NULL;
}

lv_obj_t *eapps_grid_create(lv_obj_t *parent, int cols) {
    (void)parent; (void)cols;
    return NULL;
}

lv_obj_t *eapps_list_create(lv_obj_t *parent) {
    (void)parent;
    return NULL;
}

lv_obj_t *eapps_list_item_create(lv_obj_t *list, const char *icon, const char *text, const char *sub) {
    (void)list; (void)icon; (void)text; (void)sub;
    return NULL;
}
