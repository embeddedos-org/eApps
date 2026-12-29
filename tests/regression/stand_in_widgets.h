// SPDX-License-Identifier: MIT
// Stand-ins for the functions of core/ui/src/widgets.c, so that a test of an
// app screen does not depend on how those widgets look. Include in one file.
#ifndef REGRESSION_STAND_IN_WIDGETS_H
#define REGRESSION_STAND_IN_WIDGETS_H

#include "lvgl.h"
#include "eapps/widgets.h"

lv_obj_t *eapps_card_create(lv_obj_t *parent) { return lv_obj_create(parent); }
lv_obj_t *eapps_button_create(lv_obj_t *parent, const char *text) { (void)text; return lv_button_create(parent); }
lv_obj_t *eapps_button_icon_create(lv_obj_t *parent, const char *icon, const char *text) { (void)icon; (void)text; return lv_button_create(parent); }
lv_obj_t *eapps_dialog_create(lv_obj_t *parent, const char *title, const char *message) { (void)title; (void)message; return lv_obj_create(parent); }
lv_obj_t *eapps_search_bar_create(lv_obj_t *parent) { return lv_obj_create(parent); }
lv_obj_t *eapps_text_input_create(lv_obj_t *parent, const char *placeholder) { (void)placeholder; return lv_obj_create(parent); }
lv_obj_t *eapps_grid_create(lv_obj_t *parent, int cols) { (void)cols; return lv_obj_create(parent); }
lv_obj_t *eapps_list_create(lv_obj_t *parent) { return lv_obj_create(parent); }
lv_obj_t *eapps_list_item_create(lv_obj_t *list, const char *icon, const char *text, const char *sub) { (void)icon; (void)text; (void)sub; return lv_obj_create(list); }

/* Child 0 is the header and child 1 the body, as the apps expect. */
lv_obj_t *eapps_scaffold_create(lv_obj_t *parent, const char *title, bool has_bottom_nav) {
    (void)title; (void)has_bottom_nav;
    lv_obj_t *root = lv_obj_create(parent);
    lv_obj_set_size(root, 480, 320);
    lv_obj_create(root);
    lv_obj_t *body = lv_obj_create(root);
    lv_obj_set_size(body, 470, 270);
    return root;
}

#endif
