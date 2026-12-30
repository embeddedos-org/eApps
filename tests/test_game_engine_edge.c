// SPDX-License-Identifier: MIT
// core/ui game engine: the parts tests/test_game_engine.c leaves out: the
// object pool limit, ticking, pause, AABB edges, NULL handling and the
// vector helpers on edge input.
#include "eapps_test.h"
#include "eapps/game_engine.h"

static int s_updates;
static float s_last_dt;

static void on_update(eapps_game_t *g, float dt) {
    (void)g;
    s_updates++;
    s_last_dt = dt;
}

static void test_object_pool(void) {
    TEST_SUITE("object pool");
    eapps_game_t *g = eapps_game_create(10, 10);
    ASSERT_NOT_NULL_RETURN(g, "create");
    ASSERT_EQ(g->object_count, 0, "a new game has no objects");
    ASSERT_FALSE(g->running, "a new game is not running");
    ASSERT_FLOAT_EQ(g->physics.bounce, 0.5f, 1e-6, "default bounce is 0.5");

    eapps_game_obj_t *first = eapps_game_add_obj(g);
    ASSERT_NOT_NULL_RETURN(first, "first object");
    first->pos = (eapps_vec2_t){3, 4};
    first->type = 9;
    for (int i = 1; i < EAPPS_GAME_MAX_OBJECTS; i++)
        ASSERT_NOT_NULL(eapps_game_add_obj(g), "object within the pool");
    ASSERT_EQ(g->object_count, EAPPS_GAME_MAX_OBJECTS, "pool is full");
    ASSERT_NULL(eapps_game_add_obj(g), "adding past the pool returns NULL");
    ASSERT_EQ(g->object_count, EAPPS_GAME_MAX_OBJECTS, "count stays at the limit");
    ASSERT_FLOAT_EQ(first->pos.x, 3.0f, 1e-6, "a full pool leaves existing objects alone");
    ASSERT_EQ(first->type, 9, "existing object type kept");
    ASSERT_NULL(eapps_game_add_obj(NULL), "add_obj(NULL) returns NULL");
    eapps_game_destroy(g);
    eapps_game_destroy(NULL);
}

static void test_new_object_is_clean(void) {
    TEST_SUITE("new objects start zeroed");
    eapps_game_t *g = eapps_game_create(10, 10);
    ASSERT_NOT_NULL_RETURN(g, "create");
    /* Leave junk in the slot the next object will use. */
    g->objects[0].pos = (eapps_vec2_t){99, 99};
    g->objects[0].type = 42;
    g->objects[0].user_data = g;
    eapps_game_obj_t *o = eapps_game_add_obj(g);
    ASSERT_NOT_NULL_RETURN(o, "add");
    ASSERT_TRUE(o->pos.x == 0 && o->pos.y == 0 && o->vel.x == 0 && o->size.x == 0, "pos, vel and size are zero");
    ASSERT_EQ(o->type, 0, "type is zero");
    ASSERT_NULL(o->user_data, "user_data is NULL");
    ASSERT_TRUE(o->active, "object is active");
    eapps_game_destroy(g);
}

static void test_tick_and_pause(void) {
    TEST_SUITE("tick and pause");
    eapps_game_t *g = eapps_game_create(10, 10);
    ASSERT_NOT_NULL_RETURN(g, "create");
    g->on_update = on_update;
    s_updates = 0;

    eapps_game_tick(g, 0.5f);
    ASSERT_EQ(s_updates, 0, "no update before start");
    ASSERT_FLOAT_EQ(g->elapsed, 0.0f, 1e-6, "no time passes before start");

    eapps_game_start(g);
    eapps_game_tick(g, 0.25f);
    eapps_game_tick(g, 0.25f);
    ASSERT_EQ(s_updates, 2, "each tick calls on_update once");
    ASSERT_FLOAT_EQ(s_last_dt, 0.25f, 1e-6, "on_update gets the tick's dt");
    ASSERT_FLOAT_EQ(g->elapsed, 0.5f, 1e-6, "elapsed adds up the ticks");

    eapps_game_pause(g);
    ASSERT_TRUE(g->paused, "pause pauses");
    eapps_game_tick(g, 1.0f);
    ASSERT_EQ(s_updates, 2, "no update while paused");
    ASSERT_FLOAT_EQ(g->elapsed, 0.5f, 1e-6, "no time passes while paused");
    eapps_game_pause(g);
    ASSERT_FALSE(g->paused, "a second pause resumes");
    eapps_game_tick(g, 1.0f);
    ASSERT_EQ(s_updates, 3, "updates again after resuming");

    eapps_game_pause(g);
    eapps_game_start(g);
    ASSERT_FALSE(g->paused, "start clears pause");
    ASSERT_TRUE(g->running, "start keeps running");

    g->on_update = NULL;
    eapps_game_tick(g, 1.0f);
    ASSERT_FLOAT_EQ(g->elapsed, 2.5f, 1e-6, "tick without on_update still counts time");

    eapps_game_tick(NULL, 1.0f);
    eapps_game_start(NULL);
    eapps_game_pause(NULL);
    eapps_physics_step(NULL, 1.0f);
    ASSERT_TRUE(true, "tick, start, pause and physics_step accept NULL");
    eapps_game_destroy(g);
}

static void test_physics_skips_inactive(void) {
    TEST_SUITE("physics");
    eapps_game_t *g = eapps_game_create(10, 10);
    ASSERT_NOT_NULL_RETURN(g, "create");
    g->physics.gravity = 10.0f;
    eapps_game_obj_t *moving = eapps_game_add_obj(g);
    eapps_game_obj_t *idle = eapps_game_add_obj(g);
    ASSERT_NOT_NULL_RETURN(idle, "add");
    moving->vel = (eapps_vec2_t){2, 0};
    idle->vel = (eapps_vec2_t){2, 0};
    idle->active = false;
    eapps_physics_step(g, 0.5f);
    ASSERT_FLOAT_EQ(moving->pos.x, 1.0f, 1e-6, "x moves by vel * dt");
    ASSERT_FLOAT_EQ(moving->vel.y, 5.0f, 1e-6, "gravity adds gravity * dt");
    ASSERT_FLOAT_EQ(moving->pos.y, 2.5f, 1e-6, "y uses the updated velocity");
    ASSERT_TRUE(idle->pos.x == 0 && idle->pos.y == 0 && idle->vel.y == 0, "inactive object does not move");
    eapps_physics_step(g, 0.0f);
    ASSERT_FLOAT_EQ(moving->pos.x, 1.0f, 1e-6, "dt 0 moves nothing");
    eapps_game_destroy(g);
}

static void test_aabb_edges(void) {
    TEST_SUITE("AABB edges");
    eapps_game_obj_t a = { .pos = {0, 0}, .size = {10, 10}, .active = true };
    eapps_game_obj_t right = { .pos = {10, 0}, .size = {10, 10}, .active = true };
    eapps_game_obj_t below = { .pos = {0, 10}, .size = {10, 10}, .active = true };
    eapps_game_obj_t inside = { .pos = {2, 2}, .size = {1, 1}, .active = true };
    eapps_game_obj_t neg = { .pos = {-5, -5}, .size = {6, 6}, .active = true };
    eapps_game_obj_t point = { .pos = {5, 5}, .size = {0, 0}, .active = true };
    eapps_game_obj_t edge_point = { .pos = {10, 5}, .size = {0, 0}, .active = true };
    ASSERT_FALSE(eapps_aabb_overlap(&a, &right), "touching on the right edge is not overlap");
    ASSERT_FALSE(eapps_aabb_overlap(&a, &below), "touching on the bottom edge is not overlap");
    ASSERT_TRUE(eapps_aabb_overlap(&a, &inside), "a box inside another overlaps");
    ASSERT_TRUE(eapps_aabb_overlap(&inside, &a), "overlap is symmetric");
    ASSERT_TRUE(eapps_aabb_overlap(&a, &neg), "overlap across negative coordinates");
    ASSERT_TRUE(eapps_aabb_overlap(&a, &point), "a zero-size box strictly inside overlaps");
    ASSERT_FALSE(eapps_aabb_overlap(&a, &edge_point), "a zero-size box on the edge does not");
    ASSERT_TRUE(eapps_aabb_overlap(&a, &a), "a box overlaps itself");
    ASSERT_FALSE(eapps_aabb_overlap(NULL, &a), "NULL first box");
    ASSERT_FALSE(eapps_aabb_overlap(&a, NULL), "NULL second box");
}

static void test_vectors(void) {
    TEST_SUITE("vector edge cases");
    eapps_vec2_t tiny = {0.00001f, 0.0f};
    eapps_vec2_t n = eapps_vec2_normalize(tiny);
    ASSERT_TRUE(n.x == 0 && n.y == 0, "a vector shorter than 1e-4 normalizes to zero");
    n = eapps_vec2_normalize((eapps_vec2_t){-3, 0});
    ASSERT_FLOAT_EQ(n.x, -1.0f, 1e-6, "normalize keeps the direction of a negative vector");
    n = eapps_vec2_normalize((eapps_vec2_t){0, 0.001f});
    ASSERT_FLOAT_EQ(n.y, 1.0f, 1e-5, "a short but valid vector normalizes to length 1");
    ASSERT_FLOAT_EQ(eapps_vec2_dot((eapps_vec2_t){1, 0}, (eapps_vec2_t){0, 1}), 0.0f, 1e-6, "perpendicular dot is 0");
    ASSERT_FLOAT_EQ(eapps_vec2_dot((eapps_vec2_t){1, 2}, (eapps_vec2_t){-1, -2}), -5.0f, 1e-6, "opposite dot is negative");
    eapps_vec2_t z = eapps_vec2_mul((eapps_vec2_t){7, -7}, 0.0f);
    ASSERT_TRUE(z.x == 0 && z.y == 0, "multiply by 0 gives zero");
    eapps_vec2_t r = eapps_vec2_sub(eapps_vec2_add((eapps_vec2_t){1.5f, -2}, (eapps_vec2_t){3, 4}), (eapps_vec2_t){3, 4});
    ASSERT_TRUE(r.x == 1.5f && r.y == -2.0f, "add then sub returns the start");
    ASSERT_FLOAT_EQ(eapps_vec2_len((eapps_vec2_t){-6, -8}), 10.0f, 1e-5, "length of a negative vector");
}

int main(void) {
    test_object_pool();
    test_new_object_is_clean();
    test_tick_and_pause();
    test_physics_skips_inactive();
    test_aabb_edges();
    test_vectors();
    TEST_EXIT();
}
