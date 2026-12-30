// SPDX-License-Identifier: MIT
// Edge-case and integration tests for core/common/src/registry.c.
// test_registry.c covers one or two apps; this file fills the registry to
// EAPPS_MAX_APPS, checks search and category listing against their limits,
// and calls the stored lifecycle callbacks through the registry.
#include "eapps_test.h"
#include "eapps/registry.h"

static int s_init_calls, s_deinit_calls, s_show_calls, s_hide_calls;
static bool fake_init(lv_obj_t *parent) { (void)parent; s_init_calls++; return true; }
static void fake_deinit(void) { s_deinit_calls++; }
static void fake_show(void) { s_show_calls++; }
static void fake_hide(void) { s_hide_calls++; }

static const eapps_app_lifecycle_t s_lc = { fake_init, fake_deinit, fake_show, fake_hide };
static const eapps_app_lifecycle_t s_empty_lc = { NULL, NULL, NULL, NULL };

/* ids for the capacity test; the registry keeps the pointers, so they must
 * outlive the registration */
static char s_ids[EAPPS_MAX_APPS + 1][16];

static void test_capacity(void) {
    TEST_SUITE("capacity");
    eapps_registry_init();
    int accepted = 0;
    for (int i = 0; i < EAPPS_MAX_APPS; i++) {
        snprintf(s_ids[i], sizeof(s_ids[i]), "app%02d", i);
        eapps_app_info_t info = { .id = s_ids[i], .name = s_ids[i],
                                  .category = (eapps_category_t)(i % EAPPS_CAT_COUNT) };
        if (eapps_registry_register(&info, &s_lc)) accepted++;
    }
    ASSERT_EQ(accepted, EAPPS_MAX_APPS, "registry takes EAPPS_MAX_APPS apps");
    ASSERT_EQ(eapps_registry_count(), EAPPS_MAX_APPS, "count is EAPPS_MAX_APPS");

    snprintf(s_ids[EAPPS_MAX_APPS], sizeof(s_ids[0]), "overflow");
    eapps_app_info_t extra = { .id = s_ids[EAPPS_MAX_APPS], .name = "Overflow" };
    ASSERT_FALSE(eapps_registry_register(&extra, &s_lc), "one more app is refused");
    ASSERT_EQ(eapps_registry_count(), EAPPS_MAX_APPS, "count unchanged after refusal");
    ASSERT_NULL(eapps_registry_find("overflow"), "refused app is not findable");

    /* the first and last slots are both reachable */
    ASSERT_NOT_NULL(eapps_registry_find("app00"), "first app findable");
    char last[16];
    snprintf(last, sizeof(last), "app%02d", EAPPS_MAX_APPS - 1);
    ASSERT_NOT_NULL(eapps_registry_find(last), "last app findable");

    /* init empties a full registry so it can be filled again */
    eapps_registry_init();
    ASSERT_EQ(eapps_registry_count(), 0, "init empties the registry");
    ASSERT_NULL(eapps_registry_find("app00"), "apps gone after init");
    ASSERT_TRUE(eapps_registry_register(&extra, &s_lc), "register works after init");
    eapps_registry_deinit();
}

static void test_register_rejects(void) {
    TEST_SUITE("register rejects");
    eapps_registry_init();
    eapps_app_info_t info = { .id = "a", .name = "A" };
    ASSERT_FALSE(eapps_registry_register(NULL, &s_lc), "NULL info refused");
    ASSERT_FALSE(eapps_registry_register(&info, NULL), "NULL lifecycle refused");
    ASSERT_EQ(eapps_registry_count(), 0, "nothing stored after refusals");
    /* A NULL id and a duplicate id are left to #283. */
    eapps_registry_deinit();
}

static void register_sample_apps(void) {
    eapps_registry_init();
    static const eapps_app_info_t apps[] = {
        { .id = "ecal",   .name = "eCal",     .description = "Calendar and agenda",
          .category = EAPPS_CAT_PRODUCTIVITY, .version = "1.0" },
        { .id = "enote",  .name = "eNote",    .description = "Quick NOTES",
          .category = EAPPS_CAT_PRODUCTIVITY, .version = "1.1" },
        { .id = "snake",  .name = "Snake",    .description = "Classic arcade game",
          .category = EAPPS_CAT_GAMES, .version = "2.0" },
        { .id = "tetris", .name = "Tetris",   .description = NULL,
          .category = EAPPS_CAT_GAMES, .version = "2.0" },
        { .id = "eguard", .name = NULL,       .description = "Calendar-free guard",
          .category = EAPPS_CAT_SECURITY, .version = "0.9" },
    };
    for (size_t i = 0; i < sizeof(apps) / sizeof(apps[0]); i++)
        eapps_registry_register(&apps[i], &s_lc);
}

static void test_search(void) {
    TEST_SUITE("search");
    register_sample_apps();
    const eapps_registry_entry_t *out[EAPPS_MAX_APPS];

    int n = eapps_registry_search("CALENDAR", out, EAPPS_MAX_APPS);
    ASSERT_EQ(n, 2, "description match is case-insensitive");
    ASSERT_STR_EQ(out[0]->info.id, "ecal", "results keep registration order (1)");
    ASSERT_STR_EQ(out[1]->info.id, "eguard", "results keep registration order (2)");

    n = eapps_registry_search("notes", out, EAPPS_MAX_APPS);
    ASSERT_EQ(n, 1, "upper-case description found by lower-case query");

    n = eapps_registry_search("TETR", out, EAPPS_MAX_APPS);
    ASSERT_EQ(n, 1, "name/id prefix match");
    ASSERT_STR_EQ(out[0]->info.id, "tetris", "found tetris (NULL description is skipped)");

    n = eapps_registry_search("guard", out, EAPPS_MAX_APPS);
    ASSERT_EQ(n, 1, "id match when the name is NULL");

    n = eapps_registry_search("e", out, 2);
    ASSERT_EQ(n, 2, "result count stops at max");

    n = eapps_registry_search("", out, EAPPS_MAX_APPS);
    ASSERT_EQ(n, 5, "empty query matches every app");

    ASSERT_EQ(eapps_registry_search("zzz", out, EAPPS_MAX_APPS), 0, "no match");
    ASSERT_EQ(eapps_registry_search("a-much-longer-query-than-any-name", out, EAPPS_MAX_APPS), 0,
              "query longer than every field");
    ASSERT_EQ(eapps_registry_search(NULL, out, EAPPS_MAX_APPS), 0, "NULL query");
    ASSERT_EQ(eapps_registry_search("e", NULL, EAPPS_MAX_APPS), 0, "NULL out");
    ASSERT_EQ(eapps_registry_search("e", out, 0), 0, "max 0");
    ASSERT_EQ(eapps_registry_search("e", out, -1), 0, "negative max");
    eapps_registry_deinit();
}

static void test_list_by_category(void) {
    TEST_SUITE("list_by_category");
    register_sample_apps();
    const eapps_registry_entry_t *out[EAPPS_MAX_APPS];

    int n = eapps_registry_list_by_category(EAPPS_CAT_PRODUCTIVITY, out, EAPPS_MAX_APPS);
    ASSERT_EQ(n, 2, "two productivity apps");
    ASSERT_STR_EQ(out[0]->info.id, "ecal", "category order (1)");
    ASSERT_STR_EQ(out[1]->info.id, "enote", "category order (2)");

    ASSERT_EQ(eapps_registry_list_by_category(EAPPS_CAT_GAMES, out, 1), 1, "stops at max");
    ASSERT_EQ(eapps_registry_list_by_category(EAPPS_CAT_MEDIA, out, EAPPS_MAX_APPS), 0,
              "empty category");
    ASSERT_EQ(eapps_registry_list_by_category(EAPPS_CAT_GAMES, NULL, 4), 0, "NULL out");
    ASSERT_EQ(eapps_registry_list_by_category(EAPPS_CAT_GAMES, out, 0), 0, "max 0");
    eapps_registry_deinit();
}

static void test_get_all_and_fields(void) {
    TEST_SUITE("get_all and stored fields");
    register_sample_apps();
    int count = -1;
    const eapps_registry_entry_t *all = eapps_registry_get_all(&count);
    ASSERT_EQ(count, 5, "get_all count");
    ASSERT_NOT_NULL_RETURN(all, "get_all array");
    ASSERT_STR_EQ(all[2].info.name, "Snake", "name stored");
    ASSERT_STR_EQ(all[2].info.version, "2.0", "version stored");
    ASSERT_EQ(all[2].info.category, EAPPS_CAT_GAMES, "category stored");
    ASSERT_NOT_NULL(eapps_registry_get_all(NULL), "get_all accepts NULL count");

    /* register copies the info struct: changing the caller's copy later
     * does not change the registered app */
    eapps_app_info_t info = { .id = "copy", .name = "Before" };
    eapps_registry_register(&info, &s_lc);
    info.name = "After";
    ASSERT_STR_EQ(eapps_registry_find("copy")->info.name, "Before", "info is stored by value");

    ASSERT_NULL(eapps_registry_find(NULL), "find(NULL)");
    ASSERT_NULL(eapps_registry_find(""), "find of empty id");
    ASSERT_NULL(eapps_registry_find("ECAL"), "find is case-sensitive");

    eapps_registry_deinit();
    eapps_registry_get_all(&count);
    ASSERT_EQ(count, 0, "get_all count after deinit");
}

static void test_lifecycle_dispatch(void) {
    TEST_SUITE("lifecycle dispatch");
    eapps_registry_init();
    s_init_calls = s_deinit_calls = s_show_calls = s_hide_calls = 0;
    eapps_app_info_t with = { .id = "with", .name = "With" };
    eapps_app_info_t without = { .id = "without", .name = "Without" };
    eapps_registry_register(&with, &s_lc);
    eapps_registry_register(&without, &s_empty_lc);

    const eapps_app_lifecycle_t *lc = eapps_registry_get_lifecycle("with");
    ASSERT_NOT_NULL_RETURN(lc, "lifecycle found");
    ASSERT_TRUE(lc->init(NULL), "stored init callback runs");
    lc->on_show();
    lc->on_hide();
    lc->deinit();
    ASSERT_EQ(s_init_calls, 1, "init called once");
    ASSERT_EQ(s_show_calls, 1, "on_show called once");
    ASSERT_EQ(s_hide_calls, 1, "on_hide called once");
    ASSERT_EQ(s_deinit_calls, 1, "deinit called once");

    lc = eapps_registry_get_lifecycle("without");
    ASSERT_NOT_NULL_RETURN(lc, "lifecycle with no callbacks found");
    ASSERT_TRUE(lc->init == NULL && lc->on_show == NULL, "NULL callbacks stored as NULL");

    ASSERT_NULL(eapps_registry_get_lifecycle("missing"), "unknown id has no lifecycle");
    ASSERT_NULL(eapps_registry_get_lifecycle(NULL), "NULL id has no lifecycle");
    eapps_registry_deinit();
}

int main(void) {
    printf("eApps registry edge-case tests\n");
    test_capacity();
    test_register_rejects();
    test_search();
    test_list_by_category();
    test_get_all_and_fields();
    test_lifecycle_dispatch();
    TEST_EXIT();
}
