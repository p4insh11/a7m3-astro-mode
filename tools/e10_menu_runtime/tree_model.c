#include "tree_model.h"
/* Publication is a logical transaction only. The native UI adapter will need
 * a proven owner-thread callback and independent native object ownership. */
int tree_prepare(struct astro_tree *t, struct astro_tree_view *v, unsigned id) {
    unsigned i,j;
    if (!t || !v || t->state || v->count != 6 || !v->children ||
        v->selected >= 6 || !id) return TREE_BAD_STATE;
    for (i=0;i<6;i++) {
        if (!v->children[i] || v->children[i]==id) return TREE_BAD_STATE;
        for (j=0;j<i;j++) if (v->children[i]==v->children[j]) return TREE_BAD_STATE;
    }
    t->view=v; t->original=v->children; t->saved_selected=v->selected;
    for (i=0;i<6;i++) t->stock[i]=t->staged[i]=v->children[i];
    t->staged[6]=id; t->state=1;
    return TREE_OK;
}
static int stock_matches(const struct astro_tree *t) {
    unsigned i;
    for (i=0;i<6;i++) if (t->original[i]!=t->stock[i]) return 0;
    return 1;
}
int tree_publish(struct astro_tree *t) {
    struct astro_tree_view *v;
    if (!t || t->state!=1 || !t->view) return TREE_BAD_STATE;
    v=t->view;
    if (v->count!=6 || v->children!=t->original || v->selected>=6 ||
        !stock_matches(t)) return TREE_STOCK_CHANGED;
    t->saved_selected=v->selected;
    v->children=t->staged; v->count=7; t->state=2;
    return TREE_OK;
}
int tree_rollback(struct astro_tree *t) {
    struct astro_tree_view *v;
    unsigned i;
    if (!t || !t->state || !t->view) return TREE_BAD_STATE;
    v=t->view;
    if (t->state==1) {t->state=0;return TREE_OK;}
    if (t->state!=2 || v->children!=t->staged || v->count!=7 ||
        !stock_matches(t)) return TREE_STOCK_CHANGED;
    for (i=0;i<6;i++) if (t->staged[i]!=t->stock[i]) return TREE_STOCK_CHANGED;
    if (v->selected>=6) return TREE_BUSY;
    v->count=6; v->children=t->original; t->state=0;
    return TREE_OK;
}
int tree_selftest(void) {
    unsigned ids[6]={1,2,3,4,5,6}, i;
    struct astro_tree_view v={6,3,ids};
    struct astro_tree t; t.state=0;
    if (tree_prepare(&t,&v,7)!=TREE_OK || tree_publish(&t)!=TREE_OK ||
        v.count!=7 || v.children[6]!=7 || v.selected!=3) return 1;
    for(i=0;i<6;i++) if(v.children[i]!=ids[i]) return 2;
    v.selected=6;
    if(tree_rollback(&t)!=TREE_BUSY || v.count!=7) return 3;
    v.selected=3;
    if(tree_rollback(&t)!=TREE_OK || v.count!=6 || v.children!=ids ||
       v.selected!=3) return 4;
    if(tree_prepare(&t,&v,6)!=TREE_BAD_STATE || t.state) return 5;
    if(tree_prepare(&t,&v,7)!=TREE_OK) return 6;
    ids[2]=9;
    if(tree_publish(&t)!=TREE_STOCK_CHANGED || v.count!=6 || v.children!=ids) return 7;
    ids[2]=3;
    if(tree_rollback(&t)!=TREE_OK) return 8;
    for(i=0;i<100;i++) {
        if(tree_prepare(&t,&v,7)||tree_publish(&t)||tree_rollback(&t)) return 9;
    }
    if(tree_prepare(&t,&v,7)||tree_publish(&t)) return 10;
    t.staged[0]=42;
    if(tree_rollback(&t)!=TREE_STOCK_CHANGED || v.count!=7) return 11;
    t.staged[0]=1;
    if(tree_rollback(&t)!=TREE_OK) return 12;
    return 0;
}
