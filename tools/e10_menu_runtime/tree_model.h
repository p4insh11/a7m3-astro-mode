#ifndef ASTRO_TREE_MODEL_H
#define ASTRO_TREE_MODEL_H
/* All objects here are original model objects, NOT native Sony objects.
 * The model assumes an exclusive UI owner; no cross-thread use. */
enum tree_result { TREE_OK, TREE_BAD_STATE, TREE_BUSY, TREE_STOCK_CHANGED };
struct astro_tree_view {
    unsigned count, selected;
    const unsigned *children;
};
struct astro_tree {
    struct astro_tree_view *view;
    const unsigned *original;
    unsigned saved_selected;
    unsigned stock[6], staged[7], state;
};
int tree_prepare(struct astro_tree *, struct astro_tree_view *, unsigned new_id);
int tree_publish(struct astro_tree *);
int tree_rollback(struct astro_tree *);
int tree_selftest(void);
#endif
